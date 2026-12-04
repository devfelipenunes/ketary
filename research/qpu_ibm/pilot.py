"""Research-only contract-first IBM pilot; no IBM dependency in core."""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

from qcontract import Circuit, ContractIR, transition
from qcontract.sdk_workflow import bind
from qcontract.qiskit_adapter import to_qiskit, from_qiskit
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qiskit.primitives import StatevectorSampler

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def prepare(n):
    require(n in (2, 3, 5), "Unsupported width")
    source = Circuit(n).h(0)
    for i in range(1, n):
        source.cx(0, i)
    program = source.snapshot()
    claim = transition(f"ghz-{n}", before="I"*(n-1)+"Z", after="X"*n)
    flow = bind(ContractIR(n, (claim,)))
    report = flow.verify(program)
    report.require(portable=True)
    require(flow.replay(program, report.evidence).established, "Replay failed")
    qc = to_qiskit(program)
    require(from_qiskit(qc) == program, "Adapter round trip failed")
    baseline = QuantumCircuit(n)
    baseline.h(0)
    for i in range(1, n):
        baseline.cx(0, i)
    require(Statevector.from_instruction(qc).equiv(
        Statevector.from_instruction(baseline)), "Qiskit baseline mismatch")
    return qc, hashlib.sha256(report.evidence).hexdigest()

def measured(qc, basis):
    require(basis in ("X", "Z"), "Unsupported basis")
    c = qc.copy()
    if basis == "X":
        for i in range(c.num_qubits):
            c.h(i)
    expected = Statevector.from_instruction(c).probabilities_dict()
    n = c.num_qubits
    if basis == "Z":
        require(abs(expected.get("0"*n, 0)-0.5)<1e-10 and
                abs(expected.get("1"*n, 0)-0.5)<1e-10, "Z reference failed")
    else:
        require(sum(p for k,p in expected.items() if k.count("1")%2)<1e-10,
                "X reference failed")
    c.measure_all()
    return c, expected

def metrics(counts, expected, n, basis, shots):
    require(all(len(k)==n and set(k)<=set("01") and type(v) is int
                and v>=0 for k,v in counts.items()), "Invalid counts")
    require(sum(counts.values()) == shots and shots>0, "Incorrect shot count")
    observed = {k:v/shots for k,v in counts.items()}
    tv = 0.5*sum(abs(observed.get(k,0)-expected.get(k,0))
                 for k in observed.keys() | expected.keys())
    def parity(indices):
        return sum(p*(-1)**sum(int(k[-1-i]) for i in indices)
                   for k,p in observed.items())
    stabilizers = ({"X"*n:parity(range(n))} if basis=="X" else
                   {f"Z0Z{i}":parity((0,i)) for i in range(1,n)})
    return {"counts":counts,"shots":shots,"total_variation":tv,
            "stabilizers":stabilizers}

def portfolio(widths):
    records=[]
    for n in widths:
        qc,digest=prepare(n)
        for basis in ("Z","X"):
            circuit,expected=measured(qc,basis)
            records.append((circuit,expected,{"width":n,"basis":basis,
                            "ideal_contract":"PASS","evidence_sha256":digest}))
    return records

def offline():
    records=portfolio((2,3,5))
    shots=1024
    result=StatevectorSampler(seed=42).run([x[0] for x in records],shots=shots).result()
    output=[]
    for (_,expected,row),pub in zip(records,result,strict=True):
        row.update(metrics(pub.data.meas.get_counts(),expected,row["width"],row["basis"],shots))
        require(row["total_variation"]<0.15,"Offline distribution deviation")
        require(all(abs(v-1)<1e-10 for v in row["stabilizers"].values()),
                "Offline stabilizer mismatch")
        output.append(row)
    # Negative controls: malformed counts must be rejected; altered circuit
    # must not equal the admitted circuit.
    try:
        metrics({"bad":1},{"00":1},2,"Z",1)
    except RuntimeError:
        pass
    else:
        raise RuntimeError("Malformed counts accepted")
    qc,_=prepare(2)
    changed=qc.copy()
    changed.x(1)
    require(from_qiskit(changed)!=from_qiskit(qc),"Mutation undetected")
    return {"mode":"offline","physical_jobs":0,"records":output}

def service():
    from qiskit_ibm_runtime import QiskitRuntimeService
    token=os.environ.get("IBM_QUANTUM_API_KEY")
    instance=os.environ.get("IBM_QUANTUM_CRN")
    require(bool(token and instance),"Missing IBM credentials")
    return QiskitRuntimeService(channel="ibm_quantum_platform",token=token,instance=instance)

def discover():
    svc=service()
    return {"mode":"discover","physical_jobs":0,
            "backends":[{"name":b.name,"qubits":b.num_qubits,
                         "operational":b.status().operational}
                        for b in svc.backends(simulator=False)]}

def physical(backend_name, output):
    # Exactly one job, two Bell measurement circuits, 256 shots each.
    # No retry, no automatic selection, no sessions.
    from qiskit_ibm_runtime import SamplerV2
    from qiskit.transpiler import generate_preset_pass_manager
    svc=service()
    backend=svc.backend(backend_name)
    require(backend.status().operational and not backend.configuration().simulator,
            "Physical backend unavailable")
    records=portfolio((2,))
    pm=generate_preset_pass_manager(backend=backend,optimization_level=1,seed_transpiler=42)
    isa=pm.run([r[0] for r in records])
    shots=256
    for (_,_,row),c in zip(records,isa,strict=True):
        row.update({"isa_depth":c.depth(),"isa_gates":dict(c.count_ops()),
                    "layout":str(c.layout)})
    job=SamplerV2(mode=backend).run(isa,shots=shots)
    # Persist job ID before waiting; do not retry a failed result retrieval.
    receipt={"mode":"physical_pending","job_id":job.job_id(),"backend":backend_name}
    output.write_text(json.dumps(receipt,indent=2))
    result=job.result()
    rows=[]
    for (_,expected,row),pub in zip(records,result,strict=True):
        row.update(metrics(pub.data.meas.get_counts(),expected,2,row["basis"],shots))
        rows.append(row)
    return {**receipt,"mode":"physical","records":rows}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode",choices=("offline","discover","physical"),default="offline")
    parser.add_argument("--backend")
    parser.add_argument("--acknowledge-quota",action="store_true")
    parser.add_argument("--output",type=Path,default=Path("qpu-evidence.json"))
    args=parser.parse_args()
    if args.mode=="physical" and (not args.acknowledge_quota or not args.backend):
        parser.error("Explicit backend and quota acknowledgement required")
    try:
        if args.mode=="offline":
            result=offline()
        elif args.mode=="discover":
            result=discover()
        else:
            result=physical(args.backend,args.output)
        args.output.write_text(json.dumps(result,indent=2))
        print("Completed",args.mode)
    except Exception as exc:
        # Remote exceptions may contain request data. Never print them in CI.
        if args.mode=="offline":
            raise
        print("IBM pilot failed:",type(exc).__name__,file=sys.stderr)
        return 1
    return 0

if __name__=="__main__":
    raise SystemExit(main())

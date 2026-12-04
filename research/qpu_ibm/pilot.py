"""Research-only contract-first IBM pilot; no IBM dependency in core."""
import argparse
import hashlib
import json
import os
import sys
import math
import time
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
    return {"mode":"offline","physical_jobs":0,"records":output,"matched_bell":matched_offline()}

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

def matched_portfolio():
    # Independently construct the baseline; the verified arm uses ProgramIR.
    start=time.perf_counter_ns()
    baseline=QuantumCircuit(2)
    baseline.h(0)
    baseline.cx(0,1)
    baseline_ns=time.perf_counter_ns()-start
    start=time.perf_counter_ns()
    verified,digest=prepare(2)
    verified_ns=time.perf_counter_ns()-start
    records=[]
    for basis,arms in (("Z",(("qiskit",baseline),("qcontract",verified))),
                       ("X",(("qcontract",verified),("qiskit",baseline)))):
        for arm,c in arms:
            circuit,expected=measured(c,basis)
            row={"arm":arm,"basis":basis,"width":2,"ideal_distribution":expected}
            if arm=="qcontract":
                row.update(ideal_contract="PASS",evidence_sha256=digest)
            else:
                row["ideal_contract"]="not_requested"
            records.append((circuit,expected,row))
    require(records[0][0]==records[1][0] and records[2][0]==records[3][0],
            "Matched logical circuits differ")
    # Illustrative single-call costs, not a comparative benchmark.
    return records,{"qiskit_build_ns":baseline_ns,
                    "qcontract_build_verify_replay_export_and_checks_ns":verified_ns}

def matched_isa(records,backend):
    from qiskit.transpiler import generate_preset_pass_manager
    pm=generate_preset_pass_manager(backend=backend,optimization_level=1,seed_transpiler=42)
    isa=pm.run([r[0] for r in records])
    require(isa[0]==isa[1] and isa[2]==isa[3], "Matched ISA circuits differ")
    for i in (0,2):
        require(str(isa[i].layout)==str(isa[i+1].layout),"Matched layouts differ")
    for (_,_,row),c in zip(records,isa,strict=True):
        row.update(isa_depth=c.depth(),isa_gates=dict(c.count_ops()),layout=str(c.layout))
    return isa

def wilson_parity(value,shots):
    p=(value+1)/2
    z=1.959963984540054
    denom=1+z*z/shots
    center=(p+z*z/(2*shots))/denom
    radius=z*math.sqrt(p*(1-p)/shots+z*z/(4*shots*shots))/denom
    return [max(-1,2*(center-radius)-1),min(1,2*(center+radius)-1)]

def matched_results(records,result,shots):
    rows=[]
    for (_,expected,row),pub in zip(records,result,strict=True):
        row.update(metrics(pub.data.meas.get_counts(),expected,2,row["basis"],shots))
        row["stabilizer_95pct_wilson"]={k:wilson_parity(v,shots)
                                        for k,v in row["stabilizers"].items()}
        rows.append(row)
    comparisons=[]
    for basis in ("Z","X"):
        a,b=(next(r for r in rows if r["basis"]==basis and r["arm"]==arm)
             for arm in ("qiskit","qcontract"))
        keys=a["counts"].keys()|b["counts"].keys()
        comparisons.append({"basis":basis,"between_arm_tv":sum(
            abs(a["counts"].get(k,0)-b["counts"].get(k,0)) for k in keys)/(2*shots),
            "qiskit_tv_to_ideal":a["total_variation"],
            "qcontract_tv_to_ideal":b["total_variation"],
            "stabilizer_delta_qcontract_minus_qiskit":{
                k:b["stabilizers"][k]-v for k,v in a["stabilizers"].items()}})
    return rows,comparisons

def matched_offline():
    from qiskit.providers.fake_provider import GenericBackendV2
    records,timing=matched_portfolio()
    # Check matched transpilation on a synthetic topology, not a real device.
    matched_isa(records,GenericBackendV2(num_qubits=5,seed=42))
    result=StatevectorSampler(seed=42).run([r[0] for r in records],shots=128).result()
    rows,comparison=matched_results(records,result,128)
    require(all(all(abs(v-1)<1e-10 for v in r["stabilizers"].values()) for r in rows),
            "Matched offline stabilizers failed")
    require(all(r["total_variation"]<0.20 for r in rows),"Matched offline TV failed")
    require(all(r["between_arm_tv"]<0.25 for r in comparison),"Matched offline arm TV failed")
    return {"records":rows,"comparisons":comparison,"illustrative_classical_ns":timing,
            "physical_jobs":0}

def physical(backend_name, output):
    # One job, four matched PUBs, 128 shots each (512 total).
    from qiskit_ibm_runtime import SamplerV2
    svc=service()
    backend=svc.backend(backend_name)
    require(backend.status().operational and not backend.configuration().simulator,
            "Physical backend unavailable")
    records,timing=matched_portfolio()
    isa=matched_isa(records,backend)
    shots=128
    job=SamplerV2(mode=backend).run(isa,shots=shots)
    receipt={"mode":"physical_pending","job_id":job.job_id(),"backend":backend_name,
             "total_requested_shots":512,"design":"matched Bell Qiskit vs QContract"}
    output.write_text(json.dumps(receipt,indent=2))
    print("IBM job ID:",job.job_id(),flush=True)
    result=job.result(timeout=900)
    rows,comparison=matched_results(records,result,shots)
    return {**receipt,"mode":"physical","records":rows,"comparisons":comparison,
            "illustrative_classical_ns":timing,
            "limitations":"One job; identical ISA does not establish hardware superiority. Wilson intervals assume independent shots."}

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

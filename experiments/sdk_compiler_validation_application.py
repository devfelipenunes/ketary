"""Application: proof-carrying static Clifford compilation, up to global phase.

A Qiskit transpiler is a real implementation producer, not the proof oracle.
The original input program is frozen before compilation. No routing, physical
hardware, dynamic circuits, general Clifford+T or strict-phase guarantee.
"""
import json,random,sys,time,hashlib,statistics
from pathlib import Path
from qcontract import ProgramIR,ContractIR,Observable,transition
from qcontract.models import Operation
from qcontract.domains import NamedDomain,Equivalent,Reference
from qcontract.sdk_workflow import bind,SDKPolicy
from qcontract.authoring_pilot import resources
from qiskit import QuantumCircuit,transpile
from qiskit.quantum_info import Clifford,Operator
import stim

GATES=("h","s","sdg","x","z","cx")
NAMES={"h":"H","s":"S","sdg":"S_DAG","x":"X","z":"Z","cx":"CX"}

def to_qiskit(p):
    q=QuantumCircuit(p.width)
    for o in p.operations:getattr(q,o.gate)(*o.wires)
    return q

def from_qiskit(q):
    if q.num_clbits or q.layout is not None:raise ValueError("layout/measurement not admitted")
    return ProgramIR(q.num_qubits,tuple(Operation(i.operation.name,tuple(q.find_bit(w).index for w in i.qubits)) for i in q.data))

def to_stim(p):
    return stim.Circuit("\n".join([f"I {p.width-1}"]+[NAMES[o.gate]+" "+" ".join(map(str,o.wires)) for o in p.operations])).to_tableau()

def source(n,seed,family):
    rng=random.Random(seed);ops=[]
    def add(g,*w):ops.append(Operation(g,tuple(w)))
    for round in range(3):
        if family=="graph":
            for i in range(n):add("h",i)
            for i in range(n-1):
                add("h",i+1);add("cx",i,i+1);add("h",i+1)
        elif family=="parity":
            for i in range(n-1):add("cx",i,i+1)
            for i in reversed(range(n-1)):add("cx",i,i+1)
            for i in range(n):add("s",i)
        else:
            for i in range(4*n):
                g=rng.choice(GATES);add(g,*rng.sample(range(n),2 if g=="cx" else 1))
        for i in range(n):
            add("h",i);add("h",i);add("s",i);add("sdg",i)
        for i in range(n-1):add("cx",i,i+1);add("cx",i,i+1)
    return ProgramIR(n,tuple(ops))

def cancel(p):
    inv={"s":"sdg","sdg":"s"}
    stack=[]
    for o in p.operations:
        if stack and stack[-1].wires==o.wires and inv.get(o.gate,o.gate)==stack[-1].gate:stack.pop()
        else:stack.append(o)
    return ProgramIR(p.width,tuple(stack))

def split_contracts(reference):
    """Declare complete generator basis independently from compilation.

    A Clifford is determined modulo global phase by all 2n signed generator
    images. For n>32 split into immutable plans of at most 64 claims.
    Each child must PASS with complete portable evidence before admission.
    Stim is the independent reference-image oracle, never the candidate.
    """
    n=reference.width;t=to_stim(reference).inverse();claims=[]
    for axis in ("X","Z"):
        for i in range(n):
            a=stim.PauliString(n);a[i]=axis
            image=str(t(a));b=Observable.from_label(("-" if image.startswith("-") else "")+image[1:][::-1].replace("_","I"))
            after=Observable(n,1<<i if axis=="X" else 0,1<<i if axis=="Z" else 0)
            claims.append(transition(f"{axis}{i}",before=b,after=after))
    return tuple(ContractIR(n,tuple(claims[i:i+64])) for i in range(0,len(claims),64))

def mutations(p,seed):
    # Nonidentity output Pauli is a guaranteed semantic change on any unitary.
    rng=random.Random(seed);w=rng.randrange(p.width)
    for g in ("x","z"):yield f"append-{g}",p.then(ProgramIR(p.width,(Operation(g,(w,)),))),False
    # Identity/global phase controls must not be rejected.
    yield "cancel-pair",p.then(ProgramIR(p.width,(Operation("h",(w,)),)*2)),True
    yield "global-phase",p.then(ProgramIR(p.width,tuple(Operation(g,(w,)) for g in ("x","z","x","z")))),True

def check(reference,candidate,plans):
    begin=time.perf_counter_ns();rows=[];reports=[]
    for plan in plans:
        flow=bind(plan);r=flow.verify(candidate)
        assert r.portable_complete
        rr=flow.replay(candidate,r.evidence)
        assert rr.status=="valid" and rr.verdicts==tuple(x.verdict for x in r.rows)
        rows.extend(rr.verdicts);reports.append(r.evidence)
    return all(x=="PASS" for x in rows),rows,reports,(time.perf_counter_ns()-begin)/1e6

def main():
    out=Path(sys.argv[1]);rows=[];samples=out.parent/"compiler-samples";samples.mkdir(exist_ok=True)
    for n in (4,8,16,32,64,128):
        for family in ("graph","parity","random"):
            for seed in (71,307):
                ref=source(n,seed,family);ref_digest=ref.digest;plans=split_contracts(ref)
                oracle=to_stim(ref);qc=to_qiskit(ref)
                qcl=Clifford(qc) if n<=32 else None
                u=Operator(qc) if n<=8 else None
                t=time.perf_counter_ns();opt=cancel(ref);cancel_ms=(time.perf_counter_ns()-t)/1e6
                t=time.perf_counter_ns()
                q=transpile(qc,basis_gates=list(GATES),optimization_level=1,seed_transpiler=seed)
                compiled=from_qiskit(q);compile_ms=(time.perf_counter_ns()-t)/1e6
                cases=[("local-cancel",opt,True,cancel_ms),("qiskit-transpile",compiled,True,compile_ms)]
                cases += [(name,p,want,0.) for name,p,want in mutations(compiled,seed)]
                for kind,p,expected,producer_ms in cases:
                    assert ref.digest==ref_digest
                    got,verdicts,evidence,verify_ms=check(ref,p,plans)
                    assert len(verdicts)==2*n
                    assert (to_stim(p)==oracle)==expected==got,(n,family,kind)
                    if qcl is not None:assert (Clifford(to_qiskit(p))==qcl)==expected
                    if u is not None:assert u.equiv(Operator(to_qiskit(p)))==expected
                    # Equivalent reference contract is a second route when admitted.
                    # Do not call inconclusive or unsupported a failure or proof.
                    plan=ContractIR(n,(NamedDomain("equivalence",Equivalent(Reference(n,ref.digest))),))
                    flow=bind(plan,references={ref.digest:ref})
                    r=flow.verify(p);v=r.rows[0].verdict
                    assert v in ("PASS" if expected else "FAIL","INCONCLUSIVE","UNSUPPORTED")
                    if r.portable_complete:
                        rr=flow.replay(p,r.evidence);assert rr.verdicts==(v,)
                    if n==4 and family=="graph" and seed==71:
                        f=samples/kind;f.mkdir(exist_ok=True)
                        (f/"source.json").write_bytes(ref.to_json());(f/"candidate.json").write_bytes(p.to_json())
                        for i,(c,e) in enumerate(zip(plans,evidence,strict=True)):
                            (f/f"contract-{i}.json").write_bytes(c.to_json());(f/f"evidence-{i}.json").write_bytes(e)
                        # No stale evidence can authorize a different program.
                        other=p.then(ProgramIR(n,(Operation("h",(0,)),)*2))
                        assert bind(plans[0]).replay(other,evidence[0]).status=="invalid"
                    rows.append(dict(width=n,family=family,seed=seed,kind=kind,expected=expected,accepted=got,source_gates=len(ref.operations),candidate_gates=len(p.operations),source_depth=resources(ref).depth,candidate_depth=resources(p).depth,claims=2*n,plans=len(plans),evidence_bytes=sum(map(len,evidence)),producer_ms=producer_ms,verify_and_replay_ms=verify_ms,qiskit_checked=qcl is not None,matrix_checked=u is not None,residual_verdict=v,source_sha256=ref.digest,candidate_sha256=p.digest,evidence_sha256=[hashlib.sha256(x).hexdigest() for x in evidence]))
        print(json.dumps({"width_summary":{"width":n,"cases":sum(r["width"]==n for r in rows),"accepted":sum(r["width"]==n and r["accepted"] for r in rows)}}),flush=True)
        out.write_text(json.dumps({"rows":rows},indent=2))
    summary={"cases":len(rows),"accepted":sum(r["accepted"] for r in rows),"rejected":sum(not r["accepted"] for r in rows),"properties":sum(r["claims"] for r in rows),"qiskit_crosschecks":sum(r["qiskit_checked"] for r in rows),"matrix_crosschecks":sum(r["matrix_checked"] for r in rows),"residual_decided":sum(r["residual_verdict"] in ("PASS","FAIL") for r in rows),"max_width":128}
    out.write_text(json.dumps({"scope":"static Clifford modulo global phase, complete signed generator basis in separate plans; not an atomic multi-plan SDK proof; no hardware mapping, no general non-Clifford; timings descriptive","summary":summary,"rows":rows},indent=2))
    print(json.dumps({"summary":summary}),flush=True)
if __name__=="__main__":main()

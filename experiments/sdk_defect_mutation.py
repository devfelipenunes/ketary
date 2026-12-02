"""Paired mutation study: fixed ideal semantics, not a Qiskit correctness claim."""
import json,sys,random,time
from pathlib import Path
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector,Pauli
from qcontract import Circuit,ContractIR,ProgramIR,Observable
from qcontract.models import Operation
from qcontract.sdk_workflow import bind

def qiskit(n,ops):
    c=QuantumCircuit(n)
    for op in ops:getattr(c,op.gate)(*op.wires)
    return c
def label(n,w,axis):
    l=["I"]*n;l[n-1-w]=axis;return "".join(l)
def case(n,seed):
    # Graph-state stabilizers completely specify the target.
    rng=random.Random(seed)
    edges=[(i,i+1) for i in range(n-1)]+[(i,j) for i in range(n) for j in range(i+2,n) if rng.random()<.25]
    ops=[Operation("h",(i,)) for i in range(n)]
    for i,j in edges:ops.extend((Operation("h",(j,)),Operation("cx",(i,j)),Operation("h",(j,))))
    props={}
    for i in range(n):
        l=list(label(n,i,"X"))
        for a,b in edges:
            if a==i:l[n-1-b]="Z"
            if b==i:l[n-1-a]="Z"
        props["node_"+str(i)]="".join(l)
    # Baseline: Qiskit matched stabilizer checks and a deliberately weaker
    # Z-basis probability regression. Full fidelity is the truth oracle.
    plan=ContractIR.states(n,**props);w=bind(plan)
    target=Statevector.from_instruction(qiskit(n,ops));rows=[]
    variants=[("original",tuple(ops))]
    for k in range(n):
        variants.append(("phase-Z",tuple(ops+[Operation("z",(k,))])))
        variants.append(("bit-X",tuple(ops+[Operation("x",(k,))])))
        variants.append(("identity-pair",tuple(ops+[Operation("x",(k,)),Operation("x",(k,))])))
    for k in range(min(len(ops),8)):
        variants.append(("delete",tuple(ops[:k]+ops[k+1:])))
    for kind,seq in variants:
        p=ProgramIR(n,seq)
        st=Statevector.from_instruction(qiskit(n,seq))
        fidelity=float(abs(target.inner(st))**2)
        defective=abs(fidelity-1)>1e-9
        start=time.perf_counter_ns();r=w.verify(p);qc_ns=time.perf_counter_ns()-start
        assert r.portable_complete and w.replay(p,r.evidence).status=="valid"
        start=time.perf_counter_ns()
        matched=[abs(complex(st.expectation_value(Pauli(v)))-1)<1e-9 for v in props.values()]
        matched_ns=time.perf_counter_ns()-start
        probs=max(abs(st.probabilities()-target.probabilities()))<1e-9
        assert r.accepted==all(matched)==(not defective),(n,seed,kind,fidelity)
        rows.append({"width":n,"seed":seed,"kind":kind,"defective":defective,"fidelity":fidelity,"qcontract_detected":not r.accepted,"qiskit_matched_detected":not all(matched),"qiskit_probabilities_detected":not probs,"failed_properties":[x.name for x in r.rows if x.verdict=="FAIL"],"qc_verify_ns":qc_ns,"qiskit_checks_ns_excluding_state_prep":matched_ns})
    return rows
def main():
    rows=[r for n in (3,5,8,10) for seed in (17,31,91,307) for r in case(n,seed)]
    summary={"cases":len(rows),"defects":sum(r["defective"] for r in rows),"equivalent_or_correct":sum(not r["defective"] for r in rows)}
    for k in ("qcontract_detected","qiskit_matched_detected","qiskit_probabilities_detected"):
        summary[k]={"true_positive":sum(r[k] and r["defective"] for r in rows),"false_positive":sum(r[k] and not r["defective"] for r in rows),"false_negative":sum(not r[k] and r["defective"] for r in rows)}
    Path(sys.argv[1]).write_text(json.dumps({"scope":"graph-state Clifford mutation; full fidelity oracle; matched Qiskit Pauli checks vs weaker probability-only regression; no generic advantage claim; timing scopes unequal, do not compare","summary":summary,"rows":rows},indent=2))
    print(json.dumps({"summary":summary}))
if __name__=="__main__":main()

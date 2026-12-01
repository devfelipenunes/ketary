"""Non-Clifford exact finite-domain checks, no new engine functionality."""
import json,random,sys,time,statistics
from pathlib import Path
from qcontract import Circuit,Observable,ContractIR,state_eigen,verify
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector,Pauli
from importlib.metadata import version
def main(out):
    rng=random.Random(2026120202);rows=[]
    for i in range(500):
        w=rng.randint(1,5);a=rng.randrange(w);ops=[]
        for _ in range(rng.randint(1,10)):
            g=rng.choice(("h","s","sdg","x","z","t","tdg","cx") if w>1 else ("h","s","sdg","x","z","t","tdg"));ws=rng.sample(range(w),2 if g=="cx" else 1);ops.append((g,*ws))
        ops.append(("t",a))
        inv={"h":"h","s":"sdg","sdg":"s","x":"x","z":"z","cx":"cx","t":"tdg","tdg":"t"}
        # Uncompute, then noncancelled T on a known basis state.
        good=ops+[(inv[g],*ws) for g,*ws in reversed(ops)]+[("t",a)]
        lab="".join("Z" if k==a else "I" for k in reversed(range(w)))
        for bad in (False,True):
            seq=good+([("x",a)] if bad else [])
            c=Circuit(w);q=QuantumCircuit(w)
            for g,*ws in seq:getattr(c,g)(*ws);getattr(q,g)(*ws)
            p=c.snapshot();contract=ContractIR(w,(state_eigen("target",observable=Observable.from_label(lab)),))
            expected="FAIL" if bad else "PASS"
            dense=Statevector.from_instruction(q).expectation_value(Pauli(lab))
            want="PASS" if abs(dense-1)<1e-9 else "FAIL"
            t=time.perf_counter_ns();actual=verify(p,contract,engine="native")[0].status;elapsed=time.perf_counter_ns()-t
            default=verify(p,contract)[0].status
            rows.append({"id":f"{i}:{int(bad)}","width":w,"gates":len(seq),"t_count":sum(g in ("t","tdg") for g,*_ in seq),"ops":seq,"label":lab,"expected":expected,"oracle":want,"native":actual,"default":default,"elapsed_ns":elapsed,"passed":expected==want==actual and default=="UNSUPPORTED"})
    # Genuine non-Clifford phase on a superposition: X/Y are not +1 eigenstates.
    for i in range(100):
        c=Circuit(1).h(0).t(0).snapshot();q=QuantumCircuit(1);q.h(0);q.t(0)
        lab=("X","Y","Z","-X","-Y")[i%5]
        ct=ContractIR(1,(state_eigen("phase",observable=Observable.from_label(lab)),))
        val=Statevector.from_instruction(q).expectation_value((-1 if lab.startswith("-") else 1)*Pauli(lab.lstrip("-")).to_matrix())
        want="PASS" if abs(val-1)<1e-9 else "FAIL"
        actual=verify(c,ct,engine="native")[0].status
        rows.append({"id":f"phase:{i}","label":lab,"expected":want,"native":actual,"passed":want==actual})
    counts={k:sum(r.get("native")==k for r in rows) for k in ("PASS","FAIL","INCONCLUSIVE","UNSUPPORTED")}
    report={"schema":"qcontract.nonclifford-experiment/v1","qiskit":version("qiskit"),"cases":len(rows),"passed":sum(r["passed"] for r in rows),"counts":counts,"rows":rows,"scope":"500 paired generated inverse/T cases and 5 phase predicates repeated 20 times; finite Clifford+T, not arbitrary-angle/hardware"}
    Path(out).write_text(json.dumps(report));print(json.dumps({k:v for k,v in report.items() if k!="rows"}));assert all(r["passed"] for r in rows)
if __name__=="__main__":main(sys.argv[1])

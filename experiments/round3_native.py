"""Balanced positive/negative finite-domain tests with magic-state preparation."""
import json,random,sys,statistics,time
from pathlib import Path
from qcontract import Circuit,Observable,ContractIR,state_eigen,transition,verify
from qcontract.bridge import prepare_program,lower_claim
from _qcontract_native_api import Plan,Named
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector,Pauli,Clifford,Operator
import numpy as np
def main(out):
    rng=random.Random(2026120418);rows=[];timings=[]
    for i in range(300):
        w=rng.randint(2,5);spectator=rng.randrange(1,w)
        suffix=QuantumCircuit(w);ops=[]
        for _ in range(rng.randint(6,16)):
            g=rng.choice(("h","s","sdg","x","z","cx"));ws=rng.sample(range(w),2 if g=="cx" else 1);ops.append((g,*ws));getattr(suffix,g)(*ws)
        # Magic state remains in a Clifford-conjugated product state.
        prefix=[("h",0),("t",0)]
        c=Circuit(w);q=QuantumCircuit(w)
        for g,*ws in prefix+ops:getattr(c,g)(*ws);getattr(q,g)(*ws)
        p=c.snapshot();v=Statevector.from_instruction(q)
        z="".join("Z" if k==spectator else "I" for k in reversed(range(w)))
        lab=Pauli(z).evolve(Clifford(suffix),frame="s").to_label().lstrip("+")
        for sign in (False,True):
            text=("-"+lab if not lab.startswith("-") else lab[1:]) if sign else lab
            plan=ContractIR(w,(state_eigen("magic-spectator",observable=Observable.from_label(text)),))
            e=v.expectation_value(Pauli(text));expected="PASS" if abs(e-1)<1e-9 else "FAIL"
            assert expected==("FAIL" if sign else "PASS")
            actual=verify(p,plan,engine="native")[0].status
            rows.append({"id":f"state:{i}:{int(sign)}","family":"magic-state","width":w,"ops":prefix+ops,"label":text,"expected":expected,"observed":actual,"wrong":actual in ("PASS","FAIL") and actual!=expected})
        # Genuine T transition: T commutes with Z, Clifford suffix maps it.
        c=Circuit(w).t(0);q=QuantumCircuit(w);q.t(0)
        for g,*ws in ops:getattr(c,g)(*ws);getattr(q,g)(*ws)
        p=c.snapshot();before="I"*(w-1)+"Z";after=Pauli(before).evolve(Clifford(suffix),frame="s").to_label().lstrip("+");u=Operator(q).data
        for sign in (False,True):
            lab=("-"+after if not after.startswith("-") else after[1:]) if sign else after
            plan=ContractIR(w,(transition("finite-transition",before=Observable.from_label(before),after=Observable.from_label(lab)),))
            expected="PASS" if np.linalg.norm(u.conj().T@Pauli(lab).to_matrix()@u-Pauli(before).to_matrix())<1e-9 else "FAIL"
            assert expected==("FAIL" if sign else "PASS")
            actual=verify(p,plan,engine="native")[0].status
            rows.append({"id":f"transition:{i}:{int(sign)}","family":"transition","width":w,"ops":[("t",0)]+ops,"before":before,"after":lab,"expected":expected,"observed":actual,"wrong":actual in ("PASS","FAIL") and actual!=expected})
        if i<30:
            prepared=prepare_program(p);cl=plan.claims[0];n=Plan((Named(cl.name,lower_claim(cl,w,{}, {},{})),));samples=[]
            for _ in range(9):
                t=time.perf_counter_ns();a=verify(p,plan,engine="native")[0].status;full=time.perf_counter_ns()-t
                t=time.perf_counter_ns();b=n.verify(prepared,max_work=2_000_000).results[0][1].status;reuse=time.perf_counter_ns()-t
                assert a==b==actual;samples.append({"full_ns":full,"reused_ns":reuse})
            timings.append({"id":i,"samples":samples})
    counts={s:sum(r["observed"]==s for r in rows) for s in ("PASS","FAIL","INCONCLUSIVE","UNSUPPORTED")}
    report={"schema":"qcontract.round3-native/v1","cases":len(rows),"resolved":counts["PASS"]+counts["FAIL"],"wrong":sum(r["wrong"] for r in rows),"counts":counts,"rows":rows,"timings":timings,"scope":"balanced exact state and transition predicates; magic state plus Clifford suffix and T commuting with Z; independent numerical tolerance; prepared verification private, shared CI"}
    Path(out).write_text(json.dumps(report));print(json.dumps({k:v for k,v in report.items() if k not in ("rows","timings")}));assert not report["wrong"]
if __name__=="__main__":main(sys.argv[1])

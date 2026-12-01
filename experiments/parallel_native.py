"""Profile native preparation and genuine non-cancelled Clifford+T properties."""
import json,random,statistics,sys,time
from pathlib import Path
import numpy as np
from qcontract import Circuit,Observable,ContractIR,state_eigen,verify
from qcontract.bridge import pack,prepare_program,lower_claim
from _qcontract_native_api import Named,Plan
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector,Pauli

def main(out):
    rng=random.Random(2026120302);rows=[];timings=[]
    for i in range(600):
        w=rng.randint(2,5);c=Circuit(w);q=QuantumCircuit(w)
        # T on a superposition plus interacting Clifford gates, no inverse pair construction.
        ops=[("h",0),("t",0),("cx",0,1)]
        for _ in range(rng.randint(1,8)):
            g=rng.choice(("h","s","x","z","cx","t","tdg"));ops.append((g,*rng.sample(range(w),2 if g=="cx" else 1)))
        for g,*ws in ops:getattr(c,g)(*ws);getattr(q,g)(*ws)
        p=c.snapshot();v=Statevector.from_instruction(q)
        # two random signed Pauli predicates, retain unsupported/inconclusive, do not relabel.
        for j in range(2):
            lab=rng.choice(("", "-"))+"".join(rng.choice("IXYZ") for _ in range(w))
            o=Observable.from_label(lab);plan=ContractIR(w,(state_eigen("target",observable=o),))
            ev=v.expectation_value(Pauli(lab.lstrip("-")));ev=-ev if lab.startswith("-") else ev
            want="PASS" if abs(ev-1)<1e-9 else "FAIL"
            actual=verify(p,plan,engine="native")[0].status
            rows.append({"id":f"{i}:{j}","width":w,"ops":ops,"label":lab,"expected":want,"observed":actual,"wrong":actual in ("PASS","FAIL") and actual!=want,"resolved":actual in ("PASS","FAIL")})
        if i<40:
            a=plan.claims[0];s=[]
            for _ in range(7):
                t=time.perf_counter_ns();packed=pack(p);pack_ns=time.perf_counter_ns()-t
                t=time.perf_counter_ns();prepared=prepare_program(p);prep_ns=time.perf_counter_ns()-t
                t=time.perf_counter_ns();native_plan=Plan((Named(a.name,lower_claim(a,w,{}, {},{})),));lower_ns=time.perf_counter_ns()-t
                t=time.perf_counter_ns();r=native_plan.verify(prepared,max_work=2_000_000);verify_ns=time.perf_counter_ns()-t
                assert r.results[0][1].status==actual
                s.append({"pack":pack_ns,"prepare_including_pack":prep_ns,"lower":lower_ns,"prepared_verify":verify_ns})
            timings.append({"id":i,"width":w,"gates":len(ops),"samples":s})
    counts={k:sum(r["observed"]==k for r in rows) for k in ("PASS","FAIL","INCONCLUSIVE","UNSUPPORTED")}
    report={"schema":"qcontract.parallel-native/v1","fronts":["F04","F05"],"cases":len(rows),"resolved":sum(r["resolved"] for r in rows),"wrong":sum(r["wrong"] for r in rows),"counts":counts,"rows":rows,"stage_timings":timings,"scope":"600 circuits with T on superposition; two random predicates each; numeric oracle tolerance; no dedicated host"}
    Path(out).write_text(json.dumps(report));print(json.dumps({k:v for k,v in report.items() if k not in ("rows","stage_timings")}))
    assert not report["wrong"]
if __name__=="__main__":main(sys.argv[1])

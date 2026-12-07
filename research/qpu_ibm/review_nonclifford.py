"""First structured-T differential matrix. Independent dense reference at small width."""
import json
from pathlib import Path
import numpy as np
from qiskit.quantum_info import Operator, Pauli
from qcontract import transition
from qcontract.models import ProgramIR, Operation
from qcontract.structured_t import structured_transition, replay_structured
from qcontract.qiskit_adapter import to_qiskit

def run():
    rows=[]
    # A contiguous diagonal T block; signed before/after obligations are
    # enumerated independently, not derived from the verifier.
    for n in (1,2,3):
        for prefix in ((),(Operation("h",(0,)),)):
            for suffix in ((),(Operation("h",(0,)),)):
                for k in (1,2,3,-1):
                    phase=(Operation("t" if k>0 else "tdg",(0,)),)*abs(k)
                    p=ProgramIR(n,prefix+phase+suffix)
                    u=Operator(to_qiskit(p)).data
                    for a in ("X","Y","Z"):
                        for b in ("X","Y","Z","-X","-Y","-Z"):
                            before="I"*(n-1)+a
                            after=("-" if b.startswith("-") else "")+"I"*(n-1)+b[-1]
                            claim=transition("test",before=before,after=after)
                            expected="PASS" if np.allclose(u.conj().T@Pauli(after).to_matrix()@u,Pauli(before).to_matrix(),atol=1e-10,rtol=0) else "FAIL"
                            first=structured_transition(p,claim)
                            replay=replay_structured(p,claim)
                            if first.status!=expected or replay.status!=expected or first.work!=replay.work:
                                raise RuntimeError("Differential mismatch")
                            rows.append({"width":n,"program":p.digest,"before":before,"after":after,"verdict":expected})
    claim=transition("boundary",before="Z",after="Z")
    separated=ProgramIR(1,(Operation("t",(0,)),Operation("h",(0,)),Operation("t",(0,))))
    for checker in (structured_transition,replay_structured):
        if checker(separated,claim).status!="UNSUPPORTED": raise RuntimeError("Separated block admitted")
        if checker(ProgramIR(1,(Operation("t",(0,)),)),claim,max_work=1).status!="INCONCLUSIVE": raise RuntimeError("Quota bypass")
    result={"cases":len(rows),"pass":sum(r["verdict"]=="PASS" for r in rows),"fail":sum(r["verdict"]=="FAIL" for r in rows),"boundary_controls":4,"rows":rows}
    Path("qpu-nonclifford-review.json").write_text(json.dumps(result,indent=2))
    print({k:v for k,v in result.items() if k!="rows"})
if __name__=="__main__": run()

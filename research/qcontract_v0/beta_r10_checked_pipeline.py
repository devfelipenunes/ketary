"""Research multi-pass pipeline; each stage independently replayed."""
import json,runpy
from pathlib import Path
from itertools import product
from qcontract.models import ProgramIR,Operation
from qcontract.checked_rewrite import compile_cancel,replay as replay_cancel
from qcontract.qiskit_adapter import to_qiskit
from qiskit.quantum_info import Operator
import numpy as np
R04=runpy.run_path(str(Path(__file__).with_name("beta_r04_compiler.py")))
def pipeline(p):
    mid,a=R04["compile_pass"](p)
    out,b=compile_cancel(mid)
    return mid,out,a,b
def verify(p,mid,out,a,b):
    return R04["replay"](p,mid,a) and replay_cancel(mid,out,b)=="valid"
def main():
    alphabet=[Operation(g,(w,)) for g in ("h","x","z","s","sdg","t","tdg") for w in (0,1)]
    count=reduced=0
    for a,b in product(alphabet,repeat=2):
        p=ProgramIR(2,(a,b,a,b));m,q,e1,e2=pipeline(p)
        assert verify(p,m,q,e1,e2)
        assert np.allclose(Operator(to_qiskit(p)).data,Operator(to_qiskit(q)).data,atol=1e-12,rtol=0)
        reduced+=len(q.operations)<len(p.operations);count+=1
    p=ProgramIR(2,(Operation("h",(1,)),Operation("x",(0,)),Operation("h",(1,))))
    m,q,a,b=pipeline(p)
    assert verify(p,m,q,a,b) and len(q.operations)<len(p.operations)
    assert not verify(p,m,ProgramIR(2),a,b)
    print(json.dumps({"scope":"bounded disjoint commute then inverse cancellation; no global optimum claim","cases":count,"reduced":reduced,"negative_controls":1}))
if __name__=="__main__":main()

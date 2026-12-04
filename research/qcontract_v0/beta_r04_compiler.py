"""Experimental disjoint adjacent commutation; not the default compiler."""
import json
from dataclasses import dataclass,replace
from itertools import product
from qcontract.models import ProgramIR,Operation
from qcontract.qiskit_adapter import to_qiskit
from qiskit.quantum_info import Operator
import numpy as np
@dataclass(frozen=True)
class Evidence:
    source:str
    target:str
    swaps:tuple
def compile_pass(p):
    if type(p) is not ProgramIR:raise TypeError("program")
    ops=list(p.operations);swaps=[]
    # One bounded sweep, canonical key, only disjoint adjacent operations.
    for i in range(len(ops)-1):
        a,b=ops[i:i+2]
        if (a.wires,a.gate)>(b.wires,b.gate) and set(a.wires).isdisjoint(b.wires):
            ops[i],ops[i+1]=b,a;swaps.append(i)
    target=ProgramIR(p.width,tuple(ops))
    return target,Evidence(p.digest,target.digest,tuple(swaps))
def replay(p,q,e):
    if type(p) is not ProgramIR or type(q) is not ProgramIR or type(e) is not Evidence:return False
    if p.width!=q.width or (p.digest,q.digest)!=(e.source,e.target) or type(e.swaps) is not tuple or len(e.swaps)>len(p.operations):return False
    ops=list(p.operations)
    for i in e.swaps:
        if type(i) is not int or not 0<=i<len(ops)-1:return False
        a,b=ops[i:i+2]
        if any(x==y for x in a.wires for y in b.wires):return False
        ops[i],ops[i+1]=b,a
    return tuple(ops)==q.operations
def main():
    alphabet=[Operation(g,(w,)) for g in ("h","s","sdg","x","z","t","tdg") for w in (0,1)]+[Operation("cx",(0,1)),Operation("cx",(1,0))]
    changes=0
    for a,b in product(alphabet,repeat=2):
        p=ProgramIR(2,(a,b));q,e=compile_pass(p)
        assert replay(p,q,e)
        assert np.allclose(Operator(to_qiskit(p)).data,Operator(to_qiskit(q)).data,atol=1e-12,rtol=0)
        changes+=bool(e.swaps)
        assert not replay(p,q,replace(e,target="0"*64))
    p=ProgramIR(2,(Operation("h",(0,)),Operation("z",(0,))))
    q=ProgramIR(2,tuple(reversed(p.operations)))
    assert not replay(p,q,Evidence(p.digest,q.digest,(0,)))
    assert not np.allclose(Operator(to_qiskit(p)).data,Operator(to_qiskit(q)).data)
    print(json.dumps({"scope":"strict phase disjoint commutation; no speed/optimality claim","oracle_cases":len(alphabet)**2,"changed":changes,"negative_controls":len(alphabet)**2+1}))
if __name__=="__main__":main()

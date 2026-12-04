"""Research-only sequential/tensor transition composition and clean workspace."""
import json
from dataclasses import replace
from qcontract import Circuit, transition, Observable
from qcontract.models import ProgramIR, Operation
from qcontract.portable_clifford import produce, replay
from qcontract.composed_evidence import compose
from qcontract.clean_modules import Module, verify_clean, replay_clean
from qcontract.qiskit_adapter import to_qiskit
from qiskit.quantum_info import Operator, Pauli
import numpy as np

def tensor(left, a, raw_a, right, b, raw_b):
    # Scoped rule: disjoint ordered wire blocks, signed Pauli transitions.
    for p,c,raw in ((left,a,raw_a),(right,b,raw_b)):
        r=replay(p,c,raw)
        if r.status!="valid" or r.verdict!="PASS":raise ValueError("unestablished component")
    n=left.width
    out=ProgramIR(n+right.width,left.operations+tuple(Operation(o.gate,tuple(i+n for i in o.wires)) for o in right.operations))
    def lift(x,y):
        return Observable(n+right.width,x.x|(y.x<<n),x.z|(y.z<<n),x.sign^y.sign)
    from qcontract.contracts import Claim
    return out,Claim("tensor","transition",lift(a.after,b.after),lift(a.before,b.before))

def numeric(p,c):
    def matrix(o):
        axes="".join("Y" if (o.x>>i&1 and o.z>>i&1) else "X" if o.x>>i&1 else "Z" if o.z>>i&1 else "I" for i in reversed(range(o.width)))
        return (-1)**o.sign*Pauli(axes).to_matrix()
    u=Operator(to_qiskit(p)).data
    return np.allclose(u.conj().T@matrix(c.after)@u,matrix(c.before),atol=1e-12,rtol=0)

def main():
    h=Circuit(1).h(0).snapshot()
    x=Circuit(1).x(0).snapshot()
    a=transition("h",before="Z",after="X")
    b=transition("x",before="X",after="X")
    ar,br=produce(h,a),produce(x,b)
    seq=compose(h,a,ar,x,b,br)
    assert seq.status=="valid" and numeric(seq.program,seq.claim)
    assert replay(seq.program,seq.claim,produce(seq.program,seq.claim)).verdict=="PASS"
    wrong=transition("wrong",before="-X",after="-X")
    assert compose(h,a,ar,x,wrong,produce(x,wrong)).status=="invalid"
    t,c=tensor(h,a,ar,x,b,br)
    assert numeric(t,c) and replay(t,c,produce(t,c)).verdict=="PASS"
    try:tensor(h,a,ar+b" ",x,b,br)
    except ValueError:pass
    else:raise AssertionError("tamper accepted")
    good=Module(Circuit(2).cx(0,1).cx(0,1).snapshot(),(1,))
    bad=Module(Circuit(2).cx(0,1).snapshot(),(1,))
    for m,verdict in ((good,"PASS"),(bad,"FAIL"),(good.embed(3,(2,0)),"PASS")):
        r=verify_clean(m)
        assert r.status==verdict and replay_clean(m,r)=="valid"
        assert replay_clean(m,replace(r,program_digest="0"*64))=="invalid"
        u=Operator(to_qiskit(m.program)).data
        mask=sum(1<<w for w in m.clean)
        leakage=max(sum(abs(u[j,i])**2 for j in range(len(u)) if j&mask) for i in range(len(u)) if not i&mask)
        assert (leakage<1e-12)==(verdict=="PASS")
    print(json.dumps({"scope":"bounded Clifford rules; prototype not public API","sequential":1,"tensor":1,"clean_cases":3,"negative_controls":5}))
if __name__=="__main__":main()

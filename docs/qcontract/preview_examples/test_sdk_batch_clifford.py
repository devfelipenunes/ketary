"""O01: exact bit-sliced producer and unchanged scalar independent replay."""
import random
from unittest.mock import patch
import pytest
from qcontract import ProgramIR,Observable,ContractIR,transition
from qcontract.models import Operation
from qcontract.wide_clifford import _batch_images_admitted,image
from qcontract.portable_clifford import independent_step
from qcontract.compact_evidence import produce_compact,check_compact
from qcontract.sdk_session import SDKSession

def test_every_signed_local_pauli():
    axes=tuple(Observable(2,x,z,s) for x in range(4) for z in range(4) for s in range(2))
    for gate,wires in [("h",(0,)),("s",(0,)),("sdg",(1,)),("x",(1,)),("z",(0,)),("cx",(0,1)),("cx",(1,0))]:
        op=Operation(gate,wires);p=ProgramIR(2,(op,))
        assert _batch_images_admitted(p,axes)==tuple(independent_step(a,op) for a in axes)

@pytest.mark.parametrize("n,count",[(4,1),(16,8),(64,32),(128,64),(1024,64)])
def test_batch_matches_scalar_and_independent(n,count):
    rng=random.Random(n+count);ops=[]
    for _ in range(max(256,n)):
        g=rng.choice(["h","s","sdg","x","z","cx"])
        ops.append(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))))
    p=ProgramIR(n,tuple(ops));afters=tuple(Observable(n,rng.getrandbits(n),rng.getrandbits(n),i%2) for i in range(count))
    want=[]
    for a in afters:
        cur=a
        for op in reversed(ops):cur=independent_step(cur,op)
        want.append(cur)
    assert _batch_images_admitted(p,afters)==tuple(want)
    plan=ContractIR(n,tuple(transition(str(i),before=Observable(n,o.x,o.z,o.sign^(i%3==2)),after=a) for i,(a,o) in enumerate(zip(afters,want,strict=True))))
    cap=len(ops)*count
    with patch("qcontract.compact_evidence._prefer_batch",return_value=False):old=produce_compact(p,plan,max_work=cap)
    new=produce_compact(p,plan,max_work=cap)
    assert new==old
    assert check_compact(p,plan,new,max_work=cap).verdicts==tuple("FAIL" if i%3==2 else "PASS" for i in range(count))
    with patch("qcontract.sdk_session._prefer_batch",return_value=False):old_report=SDKSession().verify(p,plan,max_work=cap)
    assert SDKSession().verify(p,plan,max_work=cap)==old_report
    assert all(r.verdict=="INCONCLUSIVE" for r in SDKSession().verify(p,plan,max_work=cap-1).rows)
    assert produce_compact(p,plan,max_work=cap-1) is None

def test_batch_state_and_transition_mixed():
    p=ProgramIR(4,(Operation("h",(0,)),Operation("h",(0,)))*64)
    claims=ContractIR.states(4,z="IIIZ",x="IIIX",neg="-IIIZ").claims
    plan=ContractIR(4,claims+(transition("map",before="IIIX",after="IIIX"),))
    with patch("qcontract.sdk_session._prefer_batch",return_value=False):a=SDKSession().verify(p,plan)
    b=SDKSession().verify(p,plan)
    assert a==b and [r.verdict for r in b.rows]==["PASS","FAIL","FAIL","PASS"]
    assert SDKSession().verify(p,plan,portable=True).portable_complete

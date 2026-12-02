"""O09: actual parser/independent table replay, compatibility and tamper controls."""
import json,random
from unittest.mock import patch
import pytest
from qcontract import ProgramIR,Observable,ContractIR,transition
from qcontract.models import Operation,canonical
from qcontract.compact_evidence import produce_compact,check_compact
from qcontract.portable_clifford import independent_step,_table_replay_admitted
from qcontract.sdk_workflow import bind,SDKPolicy
from qcontract.execution_policy import ExecutionPolicy

@pytest.mark.parametrize("gate,wires",[("h",(0,)),("s",(0,)),("sdg",(1,)),("x",(1,)),("z",(0,)),("cx",(0,1)),("cx",(1,0))])
def test_local_signed_truth_table(gate,wires):
    p=ProgramIR(2,(Operation(gate,wires),))
    obs=tuple(Observable(2,x,z,s) for x in range(4) for z in range(4) for s in (0,1))
    assert _table_replay_admitted(p,obs)==tuple(independent_step(o,p.operations[0]) for o in obs)

@pytest.mark.parametrize("n,m,k",[(4,4,514),(16,8,514),(64,32,514),(1024,64,1024)])
@pytest.mark.parametrize("interval",[0,256,4096])
def test_public_checker_matches_scalar_and_rejects_tamper(n,m,k,interval):
    rng=random.Random(n+m);ops=[]
    for _ in range(k):
        gate=rng.choice(("h","s","sdg","x","z","cx"))
        ops.append(Operation(gate,tuple(rng.sample(range(n),2 if gate=="cx" else 1))))
    p=ProgramIR(n,tuple(ops));claims=[]
    for i in range(m):
        a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),i%2);b=a
        for op in reversed(ops):b=independent_step(b,op)
        if i%4==3:b=Observable(n,b.x,b.z,b.sign^1)
        claims.append(transition(str(i),before=b,after=a))
    plan=ContractIR(n,tuple(claims));cap=k*m
    raw=produce_compact(p,plan,interval=interval,max_work=cap)
    with patch("qcontract.compact_evidence._prefer_table_replay",return_value=False):
        old=check_compact(p,plan,raw,max_work=cap)
    assert old.status=="valid" and old.checked_steps==cap
    with patch("qcontract.compact_evidence.independent_step",side_effect=AssertionError("scalar path unexpectedly used")),patch("qcontract.wide_clifford._batch_images_admitted",side_effect=AssertionError("producer reuse forbidden")):
        assert check_compact(p,plan,raw,max_work=cap)==old
    assert check_compact(p,plan,raw,max_work=cap-1).status=="exhausted"
    for key in ("program","contract"):
        obj=json.loads(raw);obj[key]="0"*64
        assert check_compact(p,plan,canonical(obj)).status=="invalid"
    obj=json.loads(raw);obj["rows"][-1]["verdict"]="PASS" if obj["rows"][-1]["verdict"]=="FAIL" else "FAIL"
    assert check_compact(p,plan,canonical(obj)).status=="invalid"
    if interval:
        obj=json.loads(raw);obj["rows"][-1]["points"][-1][-1]^=1
        assert check_compact(p,plan,canonical(obj)).status=="invalid"
        obj=json.loads(raw);obj["rows"][-1]["points"][-1][1]=True
        with patch("qcontract.compact_evidence._table_replay_admitted",side_effect=AssertionError("preflight must reject")):
            assert check_compact(p,plan,canonical(obj)).status=="invalid"
    assert not bind(plan,policy=SDKPolicy(interval=interval,max_work=cap)).replay(p,raw).established

def test_mixed_state_transition_and_execution_gate():
    p=ProgramIR(4,(Operation("h",(0,)),)*128)
    plan=ContractIR(4,ContractIR.states(4,z="IIIZ",x="IIIX",neg="-IIIZ").claims+(transition("map",before="IIIX",after="IIIX"),))
    w=bind(plan)
    report=w.verify(p)
    assert report.portable_complete and [r.verdict for r in report.rows]==["PASS","FAIL","FAIL","PASS"]
    with pytest.raises(ValueError):w.run(p,execution_policy=ExecutionPolicy())

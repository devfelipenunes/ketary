import json
import pytest
from qcontract import Circuit,ContractIR,Observable,transition
from qcontract.models import canonical,Operation,ProgramIR
from qcontract.compact_evidence import produce_compact,check_compact

@pytest.mark.parametrize("interval",[0,256,4096])
def test_compact_long_and_tamper(interval):
    p=ProgramIR(1024,(Operation("h",(0,)),)*100000)
    z=Observable(1024,0,1)
    plan=ContractIR(1024,(transition("same",before=z,after=z),transition("wrong",before=Observable(1024,0,1,1),after=z)))
    raw=produce_compact(p,plan,interval=interval,max_work=200000)
    assert raw is not None and len(raw)<1000000
    checked=check_compact(p,plan,raw,max_work=200000)
    assert (checked.status,checked.verdicts,checked.checked_steps)==("valid",("PASS","FAIL"),200000)
    assert check_compact(p,plan,raw,max_work=199999).status=="exhausted"
    assert produce_compact(p,plan,max_work=199999) is None
    obj=json.loads(raw);obj["rows"][0]["verdict"]="FAIL"
    assert check_compact(p,plan,canonical(obj)).status=="invalid"
    obj=json.loads(raw);obj["contract"]="0"*64
    assert check_compact(p,plan,canonical(obj)).status=="invalid"
    if interval:
        obj=json.loads(raw);obj["rows"][0]["points"][0][-1]^=1
        assert check_compact(p,plan,canonical(obj)).status=="invalid"
    assert check_compact(p,plan,b'{"schema":1,"schema":1}').status=="invalid"

def test_compact_scope_and_empty():
    p=Circuit(1).snapshot();plan=ContractIR.states(1,z="Z")
    assert check_compact(p,plan,produce_compact(p,plan,max_work=1),max_work=1).verdicts==("PASS",)
    assert produce_compact(Circuit(1).t(0).snapshot(),plan) is None
    with pytest.raises(ValueError):produce_compact(p,plan,interval=True)

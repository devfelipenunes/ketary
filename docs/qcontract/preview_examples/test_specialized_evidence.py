import json
import pytest
from qcontract import Circuit,ContractIR,transition
from qcontract.models import canonical
from qcontract.domains import NamedDomain,Equivalent,Reference
from qcontract.specialized_evidence import produce_specialized,check_specialized

def test_mixed_complete_refutations_and_mutations():
    p=Circuit(2).t(0).t(0).snapshot();r=Circuit(2).s(0).snapshot()
    plan=ContractIR(2,(transition("z",before="IZ",after="IZ"),transition("x",before="IX",after="IX"),NamedDomain("eq",Equivalent(Reference(2,r.digest)))))
    refs={r.digest:r};raw=produce_specialized(p,plan,references=refs,max_work=100)
    report=check_specialized(p,plan,raw,references=refs,max_work=100)
    assert report.status=="valid" and report.verdicts==("PASS","FAIL","PASS")
    assert report.routes==("structured-t","structured-t","residual-diagonal")
    assert check_specialized(p,plan,raw,references=refs,max_work=99).status=="exhausted"
    for key,val in (("program","0"*64),("contract","0"*64),("references",[]),("max_work",True)):
        o=json.loads(raw);o[key]=val
        assert check_specialized(p,plan,canonical(o),references=refs).status=="invalid"
    for key,val in (("name","other"),("route","wide-clifford"),("verdict","PASS"),("work",True),("work",0)):
        o=json.loads(raw);o["rows"][1][key]=val
        assert check_specialized(p,plan,canonical(o),references=refs).status=="invalid"
    with pytest.raises(ValueError):check_specialized(p,plan,raw,references={r.digest:p})
    assert check_specialized(p,plan,raw+b" ",references=refs).status=="invalid"

def test_partial_is_not_complete():
    p=Circuit(1).t(0).h(0).t(0).snapshot()
    plan=ContractIR.transitions(1,z=("Z","Z"))
    raw=produce_specialized(p,plan)
    assert check_specialized(p,plan,raw).status=="partial"
    p=Circuit(1).t(0).snapshot()
    raw=produce_specialized(p,plan,max_work=1)
    assert check_specialized(p,plan,raw).verdicts==("INCONCLUSIVE",)

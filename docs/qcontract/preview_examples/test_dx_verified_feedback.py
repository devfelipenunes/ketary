"""Mathematical feedback and repair against the same frozen contract."""
import pytest
from qcontract import Circuit, ContractIR
from qcontract.next_session import VerificationSession
from qcontract.domains import NamedDomain, CleanInput

def test_bell_phase_repair_without_changing_intent():
    intent=ContractIR.states(2,XX="XX",ZZ="ZZ")
    before=intent.to_json()
    flow=VerificationSession().bind(intent)
    p=Circuit(2).h(0).cx(0,1).z(0).snapshot()
    a,b=flow.explain(p)
    assert (a.name,a.status,a.observable,a.computed_image,a.replay_status)==("XX","FAIL","+XX","-IZ","valid")
    assert b.status=="PASS" and b.computed_image=="+ZI"
    assert "zero input" in a.reason
    with pytest.raises(ValueError,match="FAIL"):
        flow.compile(p)
    repaired=Circuit.from_program(p).z(0).snapshot()
    assert all(x.status=="PASS" for x in flow.explain(repaired))
    assert flow.intent.to_json()==before
    result=flow.run(flow.compile(repaired))
    assert set(result.sample(32,seed=7)) <= {"00","11"}

def test_transition_signed_image_and_mixed_profile():
    p=Circuit(1).h(0).snapshot()
    intent=ContractIR.transitions(1,flip=("-Z","X"))
    r=VerificationSession().bind(intent).explain(p)[0]
    assert (r.status,r.expected_before,r.observable,r.computed_image,r.replay_status)==("FAIL","-Z","+X","+Z","valid")
    assert "differs" in r.reason
    mixed=ContractIR(1,(intent.claims[0],NamedDomain("clean",CleanInput((0,)))))
    a,b=VerificationSession().bind(mixed).explain(p)
    assert a.status=="FAIL" and a.computed_image=="+Z"
    assert b.status=="UNSUPPORTED" and b.computed_image is None and b.replay_status=="unavailable"

def test_no_invented_images_for_missing_evidence():
    intent=ContractIR.states(1,zero="Z")
    p=Circuit(1).x(0).snapshot()
    r=VerificationSession().bind(intent,max_work=1).explain(p)[0]
    assert r.status=="FAIL" and r.computed_image=="-Z"
    p=Circuit(1).x(0).z(0).snapshot()
    r=VerificationSession().bind(intent,max_work=1).explain(p)[0]
    assert r.status=="INCONCLUSIVE" and r.computed_image is None
    r=VerificationSession().bind(intent).explain(Circuit(1).t(0).snapshot())[0]
    assert r.status=="UNSUPPORTED" and r.computed_image is None
    b=Circuit(1)
    for _ in range(4098):b.z(0)
    r=VerificationSession().bind(intent,evidence=False).explain(b.snapshot())[0]
    assert r.status=="PASS" and r.computed_image is None and r.replay_status=="unavailable"

def test_signed_y_and_order():
    p=Circuit(2).h(0).s(0).snapshot()
    plan=ContractIR.states(2,phase="IY",wire="ZI")
    a,b=VerificationSession().bind(plan).explain(p)
    assert a.status==b.status=="PASS"
    assert (a.observable,a.computed_image,b.observable,b.computed_image)==("+IY","+IZ","+ZI","+ZI")

import pytest
from qcontract import Circuit, ContractIR, state_eigen
from qcontract.next_session import VerificationSession

def test_default_and_explicit_wide_identical():
    p=Circuit(2).h(0).cx(0,1).snapshot()
    c=ContractIR.states(2,XX="XX",ZZ="ZZ")
    s=VerificationSession()
    assert s.evaluate(p,c,evidence=True)==s.evaluate(p,c,engine="wide-clifford",evidence=True)
    assert s.evaluate(p,c,engine="wide-clifford",evidence=True).require(evidence=True).accepted

def test_native_explicit_no_silent_fallback():
    p=Circuit(2).h(0).cx(0,1).snapshot()
    c=ContractIR.states(2,XX="XX",ZZ="ZZ")
    s=VerificationSession()
    r=s.evaluate(p,c,engine="native",evidence=True)
    assert all(x.route=="native" and x.verdict is None and x.reason=="native not authorized" for x in r.rows)
    with pytest.raises(ValueError,match="BLOCKED"):
        r.require()
    assert not r.portable_evidence_complete

def test_forced_wide_refuses_nonclifford_and_native_width_cap():
    p=Circuit(2).t(0).snapshot()
    c=ContractIR.states(2,XX="XX")
    r=VerificationSession(allow_native=True).evaluate(p,c,engine="wide-clifford")
    assert r.rows[0].verdict=="UNSUPPORTED" and not r.accepted
    p=Circuit(65).snapshot()
    c=ContractIR.states(65,zero="I"*64+"Z")
    r=VerificationSession(allow_native=True).evaluate(p,c,engine="native")
    assert r.rows[0].verdict=="UNSUPPORTED" and not r.accepted

@pytest.mark.parametrize("engine",[None,True,[], "fast"])
def test_invalid_engine(engine):
    with pytest.raises(ValueError,match="unknown engine"):
        VerificationSession().evaluate(Circuit(1).snapshot(),ContractIR.states(1,zero="Z"),engine=engine)

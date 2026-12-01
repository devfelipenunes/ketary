import pytest
from qcontract import Circuit, ContractIR, state_eigen
from qcontract.next_session import VerificationSession

def test_success_and_independent_replay():
    p=Circuit(2).h(0).cx(0,1).snapshot()
    c=ContractIR(2,(state_eigen("XX",observable="XX"),))
    s=VerificationSession()
    plain=s.evaluate(p,c)
    assert plain.require() is plain
    with pytest.raises(ValueError,match="complete portable evidence unavailable"):
        plain.require(evidence=True)
    checked=s.evaluate(p,c,evidence=True)
    assert checked.require(evidence=True) is checked

def test_failure_and_quota_and_blocked():
    c=ContractIR(2,(state_eigen("XX",observable="XX"),))
    s=VerificationSession()
    for p,kw,status in [
        (Circuit(2).h(0).cx(0,1).z(0).snapshot(),{},"FAIL"),
        (Circuit(2).h(0).cx(0,1).snapshot(),{"max_work":1},"INCONCLUSIVE"),
        (Circuit(2).t(0).snapshot(),{},"BLOCKED"),
    ]:
        r=s.evaluate(p,c,**kw)
        with pytest.raises(ValueError,match=status):
            r.require()
        assert not r.accepted
    with pytest.raises(TypeError):
        s.evaluate(Circuit(2).h(0).cx(0,1).snapshot(),c).require(evidence=1)

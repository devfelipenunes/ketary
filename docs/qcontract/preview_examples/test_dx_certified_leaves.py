import pytest
from qcontract import Circuit, ContractIR, transition,state_eigen
from qcontract.next_session import VerificationSession
from qcontract.portable_clifford import produce

def test_certified_composition_replays_same_leaf_bytes():
    p=Circuit(1).h(0).snapshot()
    a=transition("first",before="Z",after="X")
    b=transition("second",before="X",after="Z")
    s=VerificationSession()
    leaves=(s.certify_transition(p,a),s.certify_transition(p,b))
    assert leaves==((p,a,produce(p,a)),(p,b,produce(p,b)))
    cold=s.compose(leaves);hot=s.compose(leaves);linear=s.compose(leaves,incremental=False)
    assert cold.status==hot.status==linear.status=="valid"
    assert hot.hits==2 and hot.replayed_steps==0 and hot.logical_steps==2
    assert cold.program==linear.program and cold.claim==linear.claim
    assert s.evaluate(hot.program,ContractIR(1,(hot.claim,)),evidence=True).require(evidence=True).accepted
    assert s.compose(leaves,max_work=1).status=="exhausted"

def test_reject_refutation_unavailable_and_state_only():
    s=VerificationSession();p=Circuit(1).h(0).snapshot()
    with pytest.raises(ValueError,match="FAIL"):
        s.certify_transition(p,transition("bad",before="X",after="X"))
    with pytest.raises(ValueError,match="unavailable"):
        s.certify_transition(Circuit(1).t(0).snapshot(),transition("t",before="Z",after="Z"))
    with pytest.raises(ValueError,match="unavailable"):
        s.certify_transition(p.then(p),transition("long",before="Z",after="Z"),max_work=1)
    with pytest.raises(TypeError):
        s.certify_transition(p,state_eigen("state",observable="X"))

def test_mismatched_chain_and_mutated_evidence_fail_closed():
    s=VerificationSession();p=Circuit(1).h(0).snapshot()
    leaf=s.certify_transition(p,transition("first",before="Z",after="X"))
    assert s.compose((leaf,leaf)).status=="invalid"
    assert s.compose(((leaf[0],leaf[1],leaf[2]+b" "),)).status=="invalid"

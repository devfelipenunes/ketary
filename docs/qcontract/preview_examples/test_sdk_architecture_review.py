"""E05 source-review regression controls: immutable identity and early rejection."""
from unittest.mock import patch
import pytest
from qcontract import Circuit,ContractIR,ProgramIR,transition
from qcontract.models import Operation
from qcontract.sdk_session import SDKSession
from qcontract.sdk_workflow import replay_evidence,bind
from qcontract.specialized_evidence import check_specialized
from qcontract.domains import NamedDomain,Equivalent,Reference

def test_single_digest_for_admitted_clifford_claims():
    p=ProgramIR(4,(Operation("h",(0,)),)*256)
    plan=ContractIR(4,tuple(transition(str(i),before="IIIZ",after="IIIZ") for i in range(32)))
    original=ProgramIR.digest.fget;calls=[]
    def digest(self):
        calls.append(self)
        return original(self)
    with patch.object(ProgramIR,"digest",property(digest)):
        report=SDKSession().verify(p,plan)
    assert report.accepted and len(calls)==1 and calls[0] is p
    assert report.program_digest==p.digest
    checked=SDKSession().verify(p,plan,portable=True)
    assert checked.accepted and checked.portable_complete
    assert [r.verdict for r in report.rows]==[r.verdict for r in checked.rows]

def test_raw_size_preflight_avoids_reference_preparation():
    p=Circuit(1).t(0).t(0).snapshot();ref=Circuit(1).s(0).snapshot()
    plan=ContractIR(1,(NamedDomain("eq",Equivalent(Reference(1,ref.digest))),))
    refs={ref.digest:ref}
    with patch("qcontract.sdk_workflow.admit_references",side_effect=AssertionError("oversized envelope must not hash refs")):
        assert replay_evidence(p,plan,b"x"*8000001,references=refs).status=="invalid"
        assert replay_evidence(p,plan,None,references=refs).status=="invalid"
    with patch("qcontract.specialized_evidence.admit_references",side_effect=AssertionError("oversized envelope must not hash refs")):
        assert check_specialized(p,plan,b"x"*1000001,references=refs).status=="invalid"
    raw=bind(plan,references=refs).verify(p).evidence
    assert replay_evidence(p,plan,raw,references=refs).established
    with pytest.raises(ValueError):replay_evidence(p,plan,raw)
    with pytest.raises(ValueError):check_specialized(p,plan,raw)
    with pytest.raises(ValueError):replay_evidence(p,ContractIR.states(2,z="ZZ"),b"x"*8000001)
    with pytest.raises(ValueError):replay_evidence(p,plan,None,max_work=True)

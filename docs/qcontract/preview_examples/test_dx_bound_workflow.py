"""Bound intent is convenience, not a new verification authority."""
from dataclasses import FrozenInstanceError, replace
import pytest
from qcontract import Circuit, ContractIR, ExecutionPolicy, compile_checked, run_checked
from qcontract.next_session import VerificationSession
from qcontract.sparse_backend import ResourceLimit

def bell():
    return Circuit(2).h(0).cx(0,1).h(1).h(1).snapshot()

def intent():
    return ContractIR.states(2, XX="XX", ZZ="ZZ")

def test_bound_workflow_matches_existing_checked_lifecycle():
    plan=intent();p=bell()
    flow=VerificationSession().bind(plan)
    assert flow.intent is plan
    with pytest.raises(FrozenInstanceError):
        flow.intent=ContractIR.states(2,other="ZZ")
    assert flow.verify(p).require(evidence=True).accepted
    a=flow.compile(p)
    assert a==compile_checked(p,plan) and len(a.program.operations)==2
    assert flow.run(a)==run_checked(a,plan)
    for backend in ("sparse","dense"):
        result,usage=flow.run(a,execution_policy=ExecutionPolicy(backend=backend),report_usage=True)
        assert usage.backend==backend
        assert result.sample(32,seed=7)==run_checked(a,plan,backend=backend).sample(32,seed=7)

def test_failed_verification_cannot_compile():
    flow=VerificationSession().bind(intent())
    p=Circuit.from_program(bell()).z(0).snapshot()
    r=flow.verify(p)
    assert not r.accepted and r.rows[0].verdict=="FAIL"
    with pytest.raises(ValueError,match="FAIL"):
        flow.compile(p)
    with pytest.raises(ValueError,match="INCONCLUSIVE"):
        VerificationSession().bind(intent(),max_work=1).compile(bell())
    with pytest.raises(ValueError,match="UNSUPPORTED"):
        flow.compile(Circuit(2).t(0).snapshot())

def test_artifact_and_budget_boundaries():
    flow=VerificationSession().bind(intent());a=flow.compile(bell())
    different=VerificationSession().bind(ContractIR.states(2,other="ZZ"))
    with pytest.raises(ValueError,match="contract identity"):
        different.run(a)
    with pytest.raises(ValueError,match="rewrite not established"):
        flow.run(replace(a,evidence=replace(a.evidence,target_digest="0"*64)))
    with pytest.raises(ValueError,match="FAIL"):
        flow.run(replace(a,program=Circuit.from_program(a.program).z(0).snapshot()))
    with pytest.raises(ResourceLimit):
        flow.run(a,execution_policy=ExecutionPolicy(max_support=1))
    with pytest.raises(TypeError):
        flow.run(flow.verify(bell()))
    with pytest.raises(ValueError):
        VerificationSession().bind(intent(),max_work=True)
    with pytest.raises(TypeError):
        VerificationSession().bind(intent(),evidence=1)

def test_evidence_required_by_default_and_explicit_optout():
    plan=ContractIR.states(1,zero="Z")
    p=Circuit(1)
    for _ in range(4098):
        p.z(0)
    p=p.snapshot()
    session=VerificationSession()
    strict=session.bind(plan)
    assert strict.verify(p).accepted and not strict.verify(p).portable_evidence_complete
    with pytest.raises(ValueError,match="complete portable evidence unavailable"):
        strict.compile(p)
    relaxed=session.bind(plan,evidence=False)
    artifact=relaxed.compile(p)
    assert relaxed.run(artifact).sample(4,seed=1)=={"0":4}
    with pytest.raises(ValueError,match="complete portable evidence unavailable"):
        strict.run(artifact)

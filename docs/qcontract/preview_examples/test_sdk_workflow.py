import json
from dataclasses import FrozenInstanceError
import pytest
from qcontract import Circuit,ContractIR,ExecutionPolicy,transition
from qcontract.models import canonical
from qcontract.domains import NamedDomain,Equivalent,Reference
from qcontract.sdk_workflow import bind,SDKPolicy,replay_evidence

def test_bound_bell_checkpoint_and_mutation():
    intent=ContractIR.states(2,xx="XX",zz="ZZ")
    p=Circuit(2).h(0).cx(0,1).snapshot()
    workflow=bind(intent,policy=SDKPolicy(max_work=100,interval=256))
    report=workflow.verify(p).require(portable=True)
    assert json.loads(report.evidence)["interval"]==256
    assert workflow.replay(p,report.evidence).established
    actual,result,usage=workflow.run(p,execution_policy=ExecutionPolicy(backend="dense"))
    assert actual.evidence==report.evidence and result.program_digest==p.digest
    bad=Circuit(2).h(0).cx(0,1).z(0).snapshot()
    assert workflow.replay(bad,report.evidence).status=="invalid"
    assert [r["verdict"] for r in workflow.explain(bad)]==["FAIL","PASS"]
    with pytest.raises(ValueError):workflow.run(bad,execution_policy=ExecutionPolicy(backend="dense"))
    with pytest.raises(TypeError):workflow.run(bad,execution_policy=ExecutionPolicy(backend="dense"),report=report)
    with pytest.raises(FrozenInstanceError):workflow.policy=SDKPolicy()

def test_bound_mixed_reference_and_replay():
    p=Circuit(2).t(0).t(0).snapshot();ref=Circuit(2).s(0).snapshot()
    intent=ContractIR(2,(transition("z",before="IZ",after="IZ"),NamedDomain("eq",Equivalent(Reference(2,ref.digest)))))
    refs={ref.digest:ref};w=bind(intent,references=refs)
    refs.clear()
    r=w.verify(p).require(portable=True)
    assert w.replay(p,r.evidence).established
    assert w.run(p,execution_policy=ExecutionPolicy(backend="dense"))[1].program_digest==p.digest
    bad=json.loads(r.evidence);bad["rows"][0]["work"]=True
    assert not w.replay(p,canonical(bad)).established
    assert w.replay(p,b'{"schema":1,"schema":1}').status=="invalid"
    assert w.replay(p,canonical({"schema":"unknown"})).status=="invalid"
    with pytest.raises(ValueError):replay_evidence(p,intent,r.evidence)
    small=bind(intent,references={ref.digest:ref},policy=SDKPolicy(max_work=1))
    assert not small.replay(p,r.evidence).established
    assert not small.verify(p).portable_complete
    with pytest.raises(ValueError):small.run(p,execution_policy=ExecutionPolicy(backend="dense"))

def test_bound_refutation_is_valid_but_not_established():
    p=Circuit(1).t(0).snapshot()
    w=bind(ContractIR.transitions(1,z=("Z","Z"),x=("X","X")))
    r=w.verify(p)
    checked=w.replay(p,r.evidence)
    assert checked.status=="valid" and checked.verdicts==("PASS","FAIL") and not checked.established
    assert not r.accepted
    with pytest.raises(ValueError):w.run(p,execution_policy=ExecutionPolicy(backend="dense"))

@pytest.mark.parametrize("kwargs",[{"max_work":True},{"portable":1},{"interval":True},{"interval":1},{"portable":False,"interval":256}])
def test_policy_rejection(kwargs):
    with pytest.raises((TypeError,ValueError)):SDKPolicy(**kwargs)

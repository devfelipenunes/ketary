import math
import pytest
from qcontract import Observable
from qcontract.models import Operation
from qcontract.execution_policy import ExecutionPolicy,execute
from qcontract.sparse_backend import ResourceLimit
from qcontract.variational import RotationLibrary,Rotation,ParameterizedCircuit,optimize_variational,optimize_variational_budgeted

@pytest.mark.parametrize("strategy",["uniform","adaptive"])
def test_aggregate_preflight_and_incumbent(strategy):
    lib=RotationLibrary(max_depth=8,max_states=2048)
    t=ParameterizedCircuit(1,1,(Operation("x",(0,)),Rotation("y",0,0)))
    policy=ExecutionPolicy(backend="dense",max_work=1000,max_support=2)
    angles=(0.,math.pi/2,math.pi,3*math.pi/2)
    calls=[]
    def score(s):
        calls.append(s.program_digest)
        return s.expectation(Observable.from_label("Z"))
    r=optimize_variational_budgeted(t,lib,angles,score,policy=policy,max_total_work=2,tolerance=1e-10,search=strategy,max_evaluations=4)
    assert r.stop_reason=="aggregate_work" and r.work==2
    assert r.result.search.evaluations==len(calls)==1 and not r.result.search.complete
    assert calls[0]==r.result.bound.program.digest
    assert r.result.search.loss==pytest.approx(-1.)
    with pytest.raises(ResourceLimit,match="admits no candidate"):
        optimize_variational_budgeted(t,lib,angles,score,policy=policy,max_total_work=1,tolerance=1e-10,search=strategy)
    with pytest.raises(ValueError,match="dense"):
        optimize_variational_budgeted(t,lib,angles,score,policy=ExecutionPolicy(backend="sparse"),max_total_work=100)

def test_full_budget_parity_and_accounting():
    lib=RotationLibrary(max_depth=8,max_states=2048)
    t=ParameterizedCircuit(1,1,(Rotation("y",0,0),))
    policy=ExecutionPolicy(backend="dense",max_work=1000,max_support=2)
    angles=(0.,math.pi/2,math.pi,3*math.pi/2)
    score=lambda s:s.expectation(Observable.from_label("Z"))
    ordinary=optimize_variational(t,lib,angles,score,policy=policy,tolerance=1e-10,max_evaluations=4)
    r=optimize_variational_budgeted(t,lib,angles,score,policy=policy,tolerance=1e-10,max_total_work=1000,max_evaluations=4)
    assert r.result==ordinary and r.stop_reason=="complete_grid"
    assert r.work==sum(execute(t.bind([a],lib,tolerance=1e-10).program,policy)[1].work for a in angles)
    with pytest.raises(ValueError):
        optimize_variational_budgeted(t,lib,(0.,.123),score,policy=policy,tolerance=1e-10,max_total_work=1000)

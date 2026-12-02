import math
import pytest
from qcontract import Observable
from qcontract.execution_policy import ExecutionPolicy
from qcontract.variational import RotationLibrary,Rotation,ParameterizedCircuit,minimize_adaptive_grid,minimize_grid,optimize_variational

def test_adaptive_exact_and_truncated_budgets():
    f=lambda p:sum((x-3)**2 for x in p)
    assert minimize_adaptive_grid(f,2,levels=4,max_evaluations=16)==minimize_grid(f,2,levels=4,max_evaluations=16)
    calls=[]
    def score(p):
        calls.append(p);return f(p)
    r=minimize_adaptive_grid(score,4,levels=16,max_evaluations=128,seed=17)
    assert r.evaluations==len(calls)==len(set(calls))==128
    assert not r.complete and r.loss==min(f(p) for p in calls)
    assert r==minimize_adaptive_grid(f,4,levels=16,max_evaluations=128,seed=17)
    with pytest.raises(ValueError):minimize_adaptive_grid(f,9)
    with pytest.raises(ValueError):minimize_adaptive_grid(lambda p:float("nan"),2)

def test_natural_variational_flow():
    lib=RotationLibrary(max_depth=8,max_states=2048)
    template=ParameterizedCircuit(1,1,(Rotation("y",0,0),))
    z=Observable.from_label("Z")
    result=optimize_variational(template,lib,(0.,math.pi/2,math.pi),lambda state:state.expectation(z),policy=ExecutionPolicy(max_support=2,max_work=1000),tolerance=1e-10,search="adaptive",max_evaluations=3)
    assert result.search.complete and result.search.evaluations==3
    assert result.values==(math.pi,)
    assert result.search.loss==pytest.approx(-1)
    assert result.bound.approximations[0].within_tolerance
    with pytest.raises(ValueError):optimize_variational(template,lib,(0.,.123),lambda state:0.,policy=ExecutionPolicy(),tolerance=1e-10)

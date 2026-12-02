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


def test_contract_first_lifecycle_and_explicit_numerical_policies():
    # This is a scripted developer smoke test, not a human study.
    from qcontract import ContractIR, Circuit
    from qcontract.next_session import VerificationSession
    from qcontract.execution_policy import execute
    from qcontract.sparse_backend import ResourceLimit
    from qcontract.variational import optimize_variational_budgeted
    intent=ContractIR.states(1,negative="-Z")
    lib=RotationLibrary(max_depth=8,max_states=2048)
    template=ParameterizedCircuit(1,1,(Rotation("y",0,0),))
    z=Observable.from_label("Z")
    policy=ExecutionPolicy(backend="dense",max_support=2,max_work=1000)
    result=optimize_variational(template,lib,(0.,math.pi),lambda state:state.expectation(z),policy=policy,tolerance=1e-10,synthesis="bounded_shortest",max_evaluations=2)
    assert result.search.complete and result.search.loss==pytest.approx(-1.)
    flow=VerificationSession().bind(intent)
    report=flow.verify(result.bound.program).require(evidence=True)
    assert report.accepted and report.portable_evidence_complete
    flow.run(flow.compile(result.bound.program))
    bad=Circuit(1).snapshot()
    assert not flow.verify(bad).accepted
    with pytest.raises(ValueError):
        RotationLibrary(max_depth=0,max_states=1).synthesize("y",.3,tolerance=1e-10,strategy="bounded_shortest").require()
    with pytest.raises(ResourceLimit):
        execute(result.bound.program,ExecutionPolicy(backend="dense",max_support=1))
    partial=optimize_variational_budgeted(template,lib,(0.,math.pi),lambda state:state.expectation(z),policy=policy,tolerance=1e-10,max_total_work=1,max_evaluations=2)
    assert partial.stop_reason=="aggregate_work" and not partial.result.search.complete
    assert partial.result.search.evaluations==1 and partial.work==0

def test_optional_vector_route_preserves_result_contract():
    from qcontract import Circuit
    from qcontract.execution_policy import execute
    pytest.importorskip("numpy")
    c=Circuit(2);c.h(0);c.cx(0,1);c.t(1)
    p=c.snapshot()
    dense,u=execute(p,ExecutionPolicy(backend="dense"))
    vector,v=execute(p,ExecutionPolicy(backend="dense-vector"))
    assert vector.program_digest==dense.program_digest and vector.width==dense.width
    assert vector.amplitudes==pytest.approx(dense.amplitudes)
    assert v.work==u.work and v.peak_support==u.peak_support and v.backend=="dense-vector"

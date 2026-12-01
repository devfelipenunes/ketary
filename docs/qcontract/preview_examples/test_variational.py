import math
import pytest
from qcontract import Circuit, Observable
from qcontract.models import Operation
from qcontract.execution_policy import ExecutionPolicy
from qcontract.variational import RotationLibrary,Rotation,ParameterizedCircuit,minimize_grid,numerical_objective

def test_exact_and_unresolved_rotations():
    lib=RotationLibrary(max_depth=6,max_states=2048)
    for axis in "xyz":
        for angle in (0.,math.pi/2,-math.pi/2,math.pi/4):
            a=lib.synthesize(axis,angle,tolerance=1e-10).require()
            assert a.estimated_error<1e-10
            assert a.program.width==1
    miss=RotationLibrary(max_depth=0,max_states=1).synthesize("x",.3,tolerance=.01)
    assert not miss.within_tolerance and miss.states_examined==1
    with pytest.raises(ValueError,match="tolerance"):miss.require()
    for v in (float("nan"),float("inf"),True):
        with pytest.raises(ValueError):lib.synthesize("z",v)

def test_parameter_binding_and_objective():
    lib=RotationLibrary(max_depth=6,max_states=2048)
    t=ParameterizedCircuit(2,1,(Rotation("y",0,0),Operation("cx",(0,1))))
    a=t.bind((math.pi/2,),lib,tolerance=1e-10)
    assert a.estimated_error_bound<1e-10
    score=numerical_objective(t,lib,lambda state:-state.expectation(Observable.from_label("XX")),policy=ExecutionPolicy(max_support=4,max_work=1000))
    assert score([math.pi/2])==pytest.approx(-1)
    with pytest.raises(ValueError):t.bind((),lib)
    with pytest.raises(ValueError):ParameterizedCircuit(2,1,(Rotation("x",1,1),))
    assert t.bind((0.,),lib).program==Circuit(2).cx(0,1).snapshot()

def test_joint_search_recovers_coordinate_trap_and_budget():
    f=lambda p:0. if p==(3,3) else 1. if p==(0,0) else 2.
    r=minimize_grid(f,2,levels=4,max_evaluations=16)
    assert r.complete and r.parameters==(3,3) and r.loss==0 and r.evaluations==16
    r=minimize_grid(f,2,levels=4,max_evaluations=3)
    assert not r.complete and r.evaluations==3 and len({p for p,_ in r.trace})==3
    with pytest.raises(ValueError):minimize_grid(lambda p:float("nan"),1)

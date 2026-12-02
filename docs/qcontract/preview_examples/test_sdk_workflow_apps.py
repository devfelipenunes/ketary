"""Application-shaped end-to-end checks of the installed candidate."""
import pytest
from qcontract import Circuit,ContractIR,ExecutionPolicy,Observable,transition
from qcontract.domains import NamedDomain,Equivalent,Reference
from qcontract.sdk_workflow import bind,SDKPolicy

@pytest.mark.parametrize("width",[64,1024])
def test_wide_ghz_checked_workflow(width):
    b=Circuit(width).h(0)
    for i in range(1,width):b.cx(0,i)
    p=b.snapshot()
    x="X"*width
    z="Z"+"I"*(width-2)+"Z"
    w=bind(ContractIR.states(width,coherence=x,parity=z))
    report,state,usage=w.run(p,execution_policy=ExecutionPolicy(backend="sparse"))
    assert report.portable_complete and w.replay(p,report.evidence).established
    assert abs(state.expectation(Observable.from_label(x))-1)<1e-10
    assert set(state.sample(128,seed=31))=={"0"*width,"1"*width}
    mutant=b.z(0).snapshot()
    assert not w.verify(mutant).accepted
    with pytest.raises(ValueError):w.run(mutant,execution_policy=ExecutionPolicy(backend="sparse"))

def test_checked_phase_rotation_and_equivalence():
    p=Circuit(1).h(0).t(0).t(0).h(0).snapshot()
    ref=Circuit(1).h(0).s(0).h(0).snapshot()
    plan=ContractIR(1,(transition("x",before="X",after="X"),NamedDomain("phase-rotation",Equivalent(Reference(1,ref.digest)))))
    w=bind(plan,references={ref.digest:ref})
    report,state,usage=w.run(p,execution_policy=ExecutionPolicy(backend="dense"))
    assert w.replay(p,report.evidence).established
    assert abs(state.amplitudes[0]-(1+1j)/2)<1e-10
    assert abs(state.amplitudes[1]-(1-1j)/2)<1e-10
    wrong=Circuit(1).h(0).t(0).h(0).snapshot()
    assert [row["verdict"] for row in w.explain(wrong)]==["PASS","FAIL"]
    with pytest.raises(ValueError):w.run(wrong,execution_policy=ExecutionPolicy(backend="dense"))

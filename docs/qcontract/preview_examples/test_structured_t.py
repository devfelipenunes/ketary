import pytest
from qcontract import Circuit,Observable,transition,state_eigen
from qcontract.models import Operation,ProgramIR
from qcontract.structured_t import structured_transition,replay_structured

@pytest.mark.parametrize("width",[1,64,1024])
@pytest.mark.parametrize("residue",range(8))
def test_structured_residues(width,residue):
    p=ProgramIR(width,(Operation("t",(0,)),)*residue+(Operation("t",(0,)),Operation("tdg",(0,))))
    x=Observable(width,1,0);z=Observable(width,0,1)
    expected=("PASS" if residue==0 else "FAIL")
    for claim,want in ((transition("x",before=x,after=x),expected),(transition("z",before=z,after=z),"PASS")):
        a=structured_transition(p,claim);b=replay_structured(p,claim)
        assert a==b and a.status==want
        assert structured_transition(p,claim,max_work=a.work-1).status=="INCONCLUSIVE"
    bad=ProgramIR(width,(Operation("t",(0,)),Operation("h",(0,)),Operation("t",(0,))))
    assert structured_transition(bad,transition("x",before=x,after=x)).status=="UNSUPPORTED"
    assert replay_structured(bad,transition("x",before=x,after=x)).status=="UNSUPPORTED"

def test_structured_noninvariant():
    p=Circuit(1).h(0).t(0).t(0).snapshot()
    c=transition("change",before="Y",after="X")
    # S† X S=-Y; H(-Y)H=Y.
    assert structured_transition(p,c).status==replay_structured(p,c).status=="PASS"
    assert structured_transition(p,state_eigen("z",observable="Z")).status=="UNSUPPORTED"

import pytest
from qcontract.models import Operation,ProgramIR
from qcontract.residual_equivalence import residual_equivalence,replay_residual

@pytest.mark.parametrize("width",[2,64,1024])
def test_residual_routes(width):
    h=ProgramIR(width,(Operation("t",(0,)),Operation("cx",(0,1))))
    def mid(seq):return h.then(ProgramIR(width,tuple(Operation(g,w) for g,w in seq))).then(h)
    for x,y,want in [
        ([("t",(0,)),("t",(0,))],[("s",(0,))],"PASS"),
        ([("t",(0,))],[],"FAIL"),
        ([("x",(0,)),("z",(0,)),("x",(0,)),("z",(0,))],[],"PASS"),
        ([("h",(0,)),("z",(0,)),("h",(0,))],[("x",(0,))],"PASS"),
        ([("h",(0,)),("x",(0,)),("h",(0,))],[("x",(0,))],"FAIL"),
        ([("t",(0,)),("h",(0,))],[],"UNSUPPORTED")]:
        a,b=mid(x),mid(y);r=residual_equivalence(a,b)
        assert r==replay_residual(a,b) and r.status==want
        assert residual_equivalence(a,b,strict=True).status=="UNSUPPORTED"
        if want!="UNSUPPORTED":
            assert residual_equivalence(a,b,max_work=r.work)==r
            assert residual_equivalence(a,b,max_work=r.work-1).status=="INCONCLUSIVE"

def test_residual_empty():
    a=ProgramIR(1)
    assert residual_equivalence(a,a,max_work=1).status=="PASS"
    with pytest.raises(ValueError):residual_equivalence(a,ProgramIR(2))

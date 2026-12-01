import math
import random
import pytest
from qcontract.variational import RotationLibrary,Rotation,ParameterizedCircuit,_distance

@pytest.mark.parametrize("depth,cap",[(6,256),(20,32768)])
def test_shortest_radius_exact_reference(depth,cap):
    lib=RotationLibrary(max_depth=depth,max_states=cap)
    rng=random.Random(31)
    for axis in "xyz":
        for angle in [0.,math.pi/4,math.pi/8,-math.pi/8]+[rng.uniform(-math.pi,math.pi) for _ in range(4)]:
            half=math.remainder(angle,2*math.pi)/2
            q=[math.cos(half),0.,0.,0.];q["xyz".index(axis)+1]=math.sin(half)
            vals=[(_distance(p,tuple(q)),len(w),w) for p,w in lib._entries]
            nearest=min(vals)
            for tol in (.025,.05,.10,max(1e-15,nearest[0])):
                default=lib.synthesize(axis,angle,tolerance=tol)
                admitted=[(n,e,w) for e,n,w in vals if e<=tol]
                short=lib.synthesize(axis,angle,tolerance=tol,strategy="shortest")
                assert lib.synthesize(axis,angle,tolerance=tol)==default
                if admitted:
                    assert (len(short.program.operations),short.estimated_error,tuple(o.gate for o in short.program.operations))==min(admitted)
                    assert short.within_tolerance
                else:
                    assert short==default and not short.within_tolerance

def test_strategy_binding_and_fail_closed():
    lib=RotationLibrary(max_depth=20,max_states=32768)
    t=ParameterizedCircuit(1,1,(Rotation("y",0,0),))
    a=t.bind([math.pi/8],lib,tolerance=.1)
    b=t.bind([math.pi/8],lib,tolerance=.1,strategy="shortest")
    assert len(b.program.operations)<=len(a.program.operations)
    assert b.approximations[0].estimated_error<=.1
    with pytest.raises(ValueError):lib.synthesize("x",.3,strategy="unknown")
    with pytest.raises(ValueError):t.bind([math.pi/8],lib,strategy="unknown")
    with pytest.raises(ValueError):t.bind([.3],RotationLibrary(max_depth=0,max_states=1),tolerance=.001,strategy="shortest")

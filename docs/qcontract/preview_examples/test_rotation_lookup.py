import math,random
import pytest
from qcontract.variational import RotationLibrary,_distance

def reference(a,b):
    return min(math.sqrt(sum((x-y)**2 for x,y in zip(a,b))),
               math.sqrt(sum((x+y)**2 for x,y in zip(a,b))))

@pytest.mark.parametrize("seed",[17,31])
def test_distance_and_nearest_exact_reference(seed):
    rng=random.Random(seed);lib=RotationLibrary(max_depth=12,max_states=4096)
    for axis in "xyz":
        for angle in [0.,math.pi/4,-math.pi/2,math.pi]+[rng.uniform(-10,10) for _ in range(16)]:
            a=math.remainder(angle,2*math.pi)/2
            q=[math.cos(a),0.,0.,0.];q["xyz".index(axis)+1]=math.sin(a)
            target=tuple(q)
            for p,w in lib._entries:assert _distance(p,target)==reference(p,target)
            expected,_,word=min((reference(p,target),len(w),w) for p,w in lib._entries)
            r=lib.synthesize(axis,angle,tolerance=.1)
            assert r.estimated_error==expected and tuple(o.gate for o in r.program.operations)==word
            assert r.within_tolerance==(expected<=.1)
            again=lib.synthesize(axis,angle,tolerance=.001)
            assert again.program==r.program and again.estimated_error==expected
            assert again.within_tolerance==(expected<=.001)

def test_cache_bounded_and_tolerance_is_never_cached():
    lib=RotationLibrary(max_depth=0,max_states=1)
    r=lib.synthesize("x",.2,tolerance=.2)
    assert r.within_tolerance and not lib.synthesize("x",.2,tolerance=.001).within_tolerance
    for i in range(300):lib.synthesize("z",i/1000)
    assert len(lib._nearest_cache)==256
    assert lib.synthesize("x",.2,tolerance=.2)==r
    assert len(lib._nearest_cache)==256
    other=RotationLibrary(max_depth=0,max_states=1)
    assert not other._nearest_cache
    for v in (float("nan"),float("inf"),True):
        with pytest.raises(ValueError):lib.synthesize("x",v)

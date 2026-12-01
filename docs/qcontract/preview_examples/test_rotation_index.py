import math,random
import pytest
from qcontract.variational import RotationLibrary,_build_index,_nearest_index,_distance

def target(axis,angle):
    a=math.remainder(angle,2*math.pi)/2
    q=[math.cos(a),0.,0.,0.];q["xyz".index(axis)+1]=math.sin(a)
    return tuple(q)

@pytest.mark.parametrize("depth,cap",[(6,512),(12,4096),(20,32768)])
def test_index_preserves_exhaustive_choices(depth,cap):
    lib=RotationLibrary(max_depth=depth,max_states=cap)
    rng=random.Random(81+cap)
    for axis in "xyz":
        angles=[0.,math.pi/4,-math.pi/4,math.pi,-math.pi,math.nextafter(math.pi/4,math.inf),math.nextafter(math.pi/4,-math.inf)]
        angles += [rng.uniform(-100,100) for _ in range(12)]
        for angle in angles:
            q=target(axis,angle)
            best=min((_distance(p,q),len(w),w) for p,w in lib._entries)
            r=lib.synthesize(axis,angle,tolerance=.1)
            assert (r.estimated_error,len(r.program.operations),tuple(o.gate for o in r.program.operations))==best
            if lib._index is not None:
                got,visited=_nearest_index(lib._index,q)
                assert got==best and 1<=visited<=lib.size
            if 0<best[0]<=1:
                assert lib.synthesize(axis,angle,tolerance=best[0]).within_tolerance
                assert not lib.synthesize(axis,angle,tolerance=math.nextafter(best[0],0.)).within_tolerance

def test_sign_ties_and_length_word_ties_across_branches():
    # Identical and sign-opposite quaternions deliberately inhabit
    # different branches. Equal numerical distances must not be pruned.
    entries=tuple(((1.,0.,0.,0.) if i%2 else (-1.,0.,0.,0.),("t",)*(i%7+1)) for i in range(100))+(((1.,0.,0.,0.),("h",)),)
    root=_build_index(entries)
    for q in ((1.,0.,0.,0.),(-1.,0.,0.,0.),target("z",.1)):
        best=min((_distance(p,q),len(w),w) for p,w in entries)
        assert _nearest_index(root,q)[0]==best

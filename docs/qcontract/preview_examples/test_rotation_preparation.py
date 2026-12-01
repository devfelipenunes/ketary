import math
import pytest
from qcontract.variational import RotationLibrary,_build_index
def reference_entries(depth,cap):
    from qcontract.variational import _GENERATORS,_mul
    def canonical(q):
        n=math.sqrt(sum(v*v for v in q))
        q=tuple(v/n for v in q)
        return tuple(-v for v in q) if next(v for v in q if abs(v)>1e-12)<0 else q
    identity=(1.,0.,0.,0.);entries=[(identity,())];seen={identity};front=entries[:]
    for _ in range(depth):
        nxt=[]
        for q,word in front:
            for name,rotation in _GENERATORS:
                p=canonical(_mul(rotation,q));key=tuple(round(x,10) for x in p)
                if key in seen:continue
                if len(entries)>=cap:break
                seen.add(key);item=(p,word+(name,));entries.append(item);nxt.append(item)
            if len(entries)>=cap:break
        if not nxt or len(entries)>=cap:break
        front=nxt
    return tuple(entries)

def reference_tree(entries):
    bounds=tuple((min(p[i] for p,_ in entries),max(p[i] for p,_ in entries)) for i in range(4))
    if len(entries)<=32:return bounds,tuple(entries),None,None
    axis=max(range(4),key=lambda i:bounds[i][1]-bounds[i][0])
    ordered=sorted(entries,key=lambda row:row[0][axis]);mid=len(ordered)//2
    return bounds,None,reference_tree(ordered[:mid]),reference_tree(ordered[mid:])

@pytest.mark.parametrize("depth,cap",[(0,1),(6,512),(12,4096),(20,32768)])
def test_preparation_exact_float_identity(depth,cap):
    r=RotationLibrary(max_depth=depth,max_states=cap);old=reference_entries(depth,cap)
    assert len(r._entries)==len(old)
    for (a,w),(b,v) in zip(r._entries,old,strict=True):
        assert w==v and tuple(x.hex() for x in a)==tuple(x.hex() for x in b)
    if r._index is not None:assert r._index==reference_tree(old)

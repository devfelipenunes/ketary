"""Same-process comparison of identical library preparation and index structure."""
import math,json,statistics,time,hashlib,sys
from pathlib import Path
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

def digest(entries):
    return hashlib.sha256(json.dumps([(tuple(x.hex() for x in p),w) for p,w in entries],separators=(",",":")).encode()).hexdigest()
def main():
    rows=[]
    for depth,cap in ((12,4096),(20,32768)):
        a=[];b=[];builds=[];refbuilds=[]
        for turn in range(4):
            # Counterbalanced order, one exact library per route.
            for mode in (("old","new") if turn%2==0 else ("new","old")):
                t=time.perf_counter_ns()
                if mode=="old":
                    expected=reference_entries(depth,cap)
                    start=time.perf_counter_ns()
                    tree=reference_tree(expected) if len(expected)>=512 else None
                    refbuilds.append(time.perf_counter_ns()-start)
                    a.append(time.perf_counter_ns()-t)
                else:
                    lib=RotationLibrary(max_depth=depth,max_states=cap)
                    b.append(time.perf_counter_ns()-t)
                    start=time.perf_counter_ns()
                    rebuilt=_build_index(lib._entries) if lib._index is not None else None
                    builds.append(time.perf_counter_ns()-start)
                    assert rebuilt==lib._index
            assert digest(expected)==digest(lib._entries) and tree==lib._index
        rows.append(dict(depth=depth,cap=cap,states=lib.size,entries_sha256=digest(expected),old_ns=a,new_ns=b,old_index_ns=refbuilds,new_index_ns=builds,median_prepare_ratio=statistics.median(a)/statistics.median(b),median_index_ratio=statistics.median(refbuilds)/statistics.median(builds)))
    result=dict(scope="same process counterbalanced order; identical floating library words and tree; no memory measurement",rows=rows)
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result))
if __name__=="__main__":main()

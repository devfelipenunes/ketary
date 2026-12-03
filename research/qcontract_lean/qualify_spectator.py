"""Independent finite global Gaussian-integer vector oracle.

No dependence on Lean's slice/factorization implementation. Use integer
pairs (not floating-point complex numbers). The installed wheel provides
the propagated mask; compare both sides of the full-vector relation.
"""
import itertools
import json
import pathlib
import sys
from functools import lru_cache
from qcontract.models import Observable,Operation,ProgramIR
from qcontract.wide_clifford import image

WIDTHS=(2,3,4)
SEEDS=(0,1,7)
GATES=("h","s","sdg","x","z","cx")
def neg(a):return (-a[0],-a[1])
def add(a,b):return (a[0]+b[0],a[1]+b[1])
def sub(a,b):return add(a,neg(b))
def phase(a,k):
    r,i=a
    return ((r,i),(-i,r),(-r,-i),(i,-r))[k%4]
def pauli(v,x,z,s):
    return tuple(phase(v[k^x],(x&z).bit_count()+2*s+2*((k^x)&z).bit_count())
                 for k in range(len(v)))
def gate(v,g,c,t):
    a=1<<c;b=1<<t
    def at(k):
        if g=="h":
            lo=v[k&~a];hi=v[k|a]
            return sub(lo,hi) if k&a else add(lo,hi)
        if g=="s":return phase(v[k],1 if k&a else 0)
        if g=="sdg":return phase(v[k],3 if k&a else 0)
        if g=="x":return v[k^a]
        if g=="z":return neg(v[k]) if k&a else v[k]
        if g=="cx":return v[k^b] if k&a else v[k]
        raise ValueError(g)
    return tuple(at(k) for k in range(len(v)))
@lru_cache(maxsize=None)
def reference(n,c,t,seed,g):
    x=(17*seed+3)%(1<<n);z=(23*seed+5)%(1<<n);s=seed%2
    op=Operation(g,(c,t) if g=="cx" else (c,))
    p=ProgramIR(n,(op,))
    r=image(p,Observable(n,x,z,s))
    assert r.status=="PASS"
    v=tuple((k%7-3,(3*k+seed)%11-5) for k in range(1<<n))
    lhs=gate(pauli(v,*r.image.mask_for(n)),g,c,t)
    rhs=pauli(gate(v,g,c,t),x,z,s)
    assert lhs==rhs,(n,c,t,seed,g)
    return lhs,rhs
def run(log):
    seen=[];rows=[]
    for line in pathlib.Path(log).read_text(encoding="utf-8").splitlines():
        if not line.startswith("SPECTATOR_ROW,"):continue
        _,n,c,t,seed,g,k,lr,li,rr,ri=line.split(",")
        n,c,t,seed,k,lr,li,rr,ri=map(int,(n,c,t,seed,k,lr,li,rr,ri))
        l,r=reference(n,c,t,seed,g)
        assert l[k]==(lr,li) and r[k]==(rr,ri),(n,c,t,seed,g,k)
        seen.append((n,c,t,seed,g,k))
        rows.append({"width":n,"control":c,"target":t,"seed":seed,"gate":g,"index":k,"lhs":[lr,li],"rhs":[rr,ri]})
    expected=[(n,c,t,seed,g,k) for n in WIDTHS for c in range(n) for t in range(n)
              if c!=t for seed in SEEDS for g in GATES for k in range(1<<n)]
    assert seen==expected,(len(seen),len(expected))
    result={"scope":"Finite global Gaussian-integer vector oracle for relative factorization; not pair-independence proof",
            "vector_cases":reference.cache_info().currsize,"coordinate_cases":len(rows),"rows":rows}
    pathlib.Path("lean-spectator-differential.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print({k:v for k,v in result.items() if k!="rows"})
if __name__=="__main__":run(sys.argv[1])

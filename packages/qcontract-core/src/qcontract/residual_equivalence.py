"""Opt-in exact residual equivalence up to scalar phase, bounded logical work."""
from dataclasses import dataclass
from .models import ProgramIR,Observable
from .wide_clifford import step
DIAGONAL={"t":1,"tdg":-1,"s":2,"sdg":-2,"z":4}

@dataclass(frozen=True,slots=True)
class ResidualDecision:
    status:str
    route:str
    work:int

def _validate(a,b,strict,max_work):
    if type(a) is not ProgramIR or type(b) is not ProgramIR or a.width!=b.width:raise ValueError("matching programs")
    if type(strict) is not bool or type(max_work) is not int or not 1<=max_work<=2_000_000:raise ValueError("policy")

def residual_equivalence(a,b,*,strict=False,max_work=2_000_000):
    _validate(a,b,strict,max_work)
    scan=len(a.operations)+len(b.operations)
    if scan>max_work:return ResidualDecision("INCONCLUSIVE","scan",0)
    if strict:return ResidualDecision("UNSUPPORTED","strict-phase",scan)
    x,y=a.operations,b.operations;i=0
    while i<min(len(x),len(y)) and x[i]==y[i]:i+=1
    x,y=x[i:],y[i:];j=0
    while j<min(len(x),len(y)) and x[-1-j]==y[-1-j]:j+=1
    if j:x,y=x[:-j],y[:-j]
    size=len(x)+len(y)
    if all(o.gate in DIAGONAL for o in x+y):
        work=scan+size
        if work>max_work:return ResidualDecision("INCONCLUSIVE","diagonal",scan)
        res={}
        for seq,sgn in ((x,1),(y,-1)):
            for o in seq:res[o.wires[0]]=(res.get(o.wires[0],0)+sgn*DIAGONAL[o.gate])%8
        return ResidualDecision("FAIL" if any(res.values()) else "PASS","diagonal",work)
    if any(o.gate in ("t","tdg") for o in x+y):return ResidualDecision("UNSUPPORTED","mixed",scan)
    work=scan+2*a.width*size
    if work>max_work:return ResidualDecision("INCONCLUSIVE","clifford",scan)
    for i in range(a.width):
        for q in ((1<<i,0,0),(0,1<<i,0)):
            l=r=q
            for o in reversed(x):l=step(l,o)
            for o in reversed(y):r=step(r,o)
            if l!=r:return ResidualDecision("FAIL","clifford",work)
    return ResidualDecision("PASS","clifford",work)

def replay_residual(a,b,*,strict=False,max_work=2_000_000):
    """Independent trimming and generator checker."""
    from .portable_clifford import independent_step
    _validate(a,b,strict,max_work)
    scan=len(a.operations)+len(b.operations)
    if scan>max_work:return ResidualDecision("INCONCLUSIVE","scan",0)
    if strict:return ResidualDecision("UNSUPPORTED","strict-phase",scan)
    l,r=a.operations,b.operations
    start=0;end_l=len(l);end_r=len(r)
    for p,q in zip(l,r):
        if p!=q:break
        start+=1
    while end_l>start and end_r>start and l[end_l-1]==r[end_r-1]:
        end_l-=1;end_r-=1
    x=l[start:end_l];y=r[start:end_r];size=len(x)+len(y)
    if all(o.gate in DIAGONAL for o in x+y):
        work=scan+size
        if work>max_work:return ResidualDecision("INCONCLUSIVE","diagonal",scan)
        from collections import Counter
        def phases(seq):
            c=Counter()
            for o in seq:c[o.wires[0]]+=DIAGONAL[o.gate]
            return c
        a1,b1=phases(x),phases(y)
        ok=all((a1[w]-b1[w])%8==0 for w in a1.keys()|b1.keys())
        return ResidualDecision("PASS" if ok else "FAIL","diagonal",work)
    if any(o.gate in ("t","tdg") for o in x+y):return ResidualDecision("UNSUPPORTED","mixed",scan)
    work=scan+2*a.width*size
    if work>max_work:return ResidualDecision("INCONCLUSIVE","clifford",scan)
    for axis in ("x","z"):
        for wire in range(a.width):
            q=Observable(a.width,1<<wire if axis=="x" else 0,1<<wire if axis=="z" else 0)
            images=[]
            for seq in (x,y):
                cur=q
                for o in reversed(seq):cur=independent_step(cur,o)
                images.append(cur)
            if images[0]!=images[1]:return ResidualDecision("FAIL","clifford",work)
    return ResidualDecision("PASS","clifford",work)

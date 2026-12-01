"""Experimental prepared Clifford verifier; trusted immutable inputs."""
from dataclasses import dataclass
from .models import ProgramIR,Observable
from .wide_clifford import Report
from .engine_selection import Verdict,select

@dataclass(frozen=True,slots=True,init=False)
class Prepared:
    program: ProgramIR
    digest: str
    ops: tuple
    def __init__(self,program):
        if type(program) is not ProgramIR:raise TypeError("typed program required")
        object.__setattr__(self,"program",program)
        object.__setattr__(self,"digest",program.digest)
        object.__setattr__(self,"ops",tuple((o.gate,1<<o.wires[0],1<<o.wires[1] if len(o.wires)==2 else 0) for o in reversed(program.operations)))

def propagate(ops,observable):
    x,z,s=observable.x,observable.z,observable.sign
    for gate,a,b in ops:
        xa,za=bool(x&a),bool(z&a)
        if gate=="h":
            s^=int(xa and za)
            if xa!=za:x^=a;z^=a
        elif gate in ("s","sdg"):
            if xa:s^=int(not za if gate=="s" else za);z^=a
        elif gate=="x":s^=int(za)
        elif gate=="z":s^=int(xa)
        elif gate=="cx":
            xb,zb=bool(x&b),bool(z&b)
            s^=int(xa and zb and (xb^za^True))
            if xa:x^=b
            if zb:z^=a
        else:raise ValueError("unsupported gate")
    return Observable(observable.width,x,z,s)

def prepared_verify(p,plan,*,max_work=2_000_000):
    if type(p) is not Prepared:raise TypeError("prepared input")
    if type(max_work) is not int or not 1<=max_work<=2_000_000:raise ValueError("logical work cap")
    route=select(p.program,plan,engine="wide-clifford")
    q=max_work//len(plan.claims)
    if route.engine=="unsupported":return tuple(Verdict(c.name,"UNSUPPORTED",route.engine,p.digest,q,0,route.reason) for c in plan.claims)
    out=[]
    for c in plan.claims:
        if q==0:out.append(Verdict(c.name,"INCONCLUSIVE",route.engine,p.digest,0,0));continue
        if len(p.ops)>q:r=Report("INCONCLUSIVE",p.digest,None,0,None)
        else:
            im=propagate(p.ops,c.after)
            ok=im==c.before if c.domain=="transition" else im.x==0 and im.sign==0
            r=Report("PASS" if ok else "FAIL",p.digest,im,len(p.ops),None)
        out.append(Verdict(c.name,r.status,route.engine,p.digest,q,r.work,r))
    return tuple(out)


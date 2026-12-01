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
    basis: tuple[Observable,...]|None
    def __init__(self,program,*,prepare_basis=False):
        if type(program) is not ProgramIR:raise TypeError("typed program required")
        if type(prepare_basis) is not bool:raise TypeError("private preparation flag")
        if prepare_basis and not _basis_admitted(program):raise ValueError("basis preparation admission")
        object.__setattr__(self,"program",program)
        object.__setattr__(self,"digest",program.digest)
        object.__setattr__(self,"ops",tuple((o.gate,1<<o.wires[0],1<<o.wires[1] if len(o.wires)==2 else 0) for o in reversed(program.operations)))
        object.__setattr__(self,"basis",_forward_basis(program) if prepare_basis else None)

# Private bounded experimental policy. No new public API or verdict semantics.
# Only a CURRENT eligible batch can justify setup, not a predicted future load.
_BASIS_MAX_GATES=8192
_BASIS_MIN_CLAIMS=32

def _basis_admitted(program):
    n=len(program.operations)
    return 2*program.width-1<=n<=_BASIS_MAX_GATES and all(o.gate not in ("t","tdg") for o in program.operations)

def basis_worthwhile(program,plan,quota):
    n=len(program.operations)
    if len(plan.claims)<_BASIS_MIN_CLAIMS or quota<n or not _basis_admitted(program):
        return False
    # Match the sparse/mixed held-out workload, not dense arbitrary batches.
    support=sum(c.after.x.bit_count()+c.after.z.bit_count() for c in plan.claims)
    return support*2<=program.width*len(plan.claims)

def _combine(a,b,phase=0):
    x,z=a.x^b.x,a.z^b.z
    k=((a.x&a.z).bit_count()+(b.x&b.z).bit_count()+2*(a.sign+b.sign+(a.z&b.x).bit_count())+phase-(x&z).bit_count())%4
    if k not in (0,2):raise ArithmeticError("non-Hermitian generator product")
    return Observable(a.width,x,z,k//2)

def _flip(o):
    return Observable(o.width,o.x,o.z,1-o.sign)

def _forward_basis(program):
    w=program.width
    x=[Observable(w,1<<i,0) for i in range(w)]
    z=[Observable(w,0,1<<i) for i in range(w)]
    for op in program.operations:
        g=op.gate;a=op.wires[0]
        if g=="h":x[a],z[a]=z[a],x[a]
        elif g=="s":x[a]=_combine(x[a],z[a],3)
        elif g=="sdg":x[a]=_combine(x[a],z[a],1)
        elif g=="x":z[a]=_flip(z[a])
        elif g=="z":x[a]=_flip(x[a])
        elif g=="cx":
            b=op.wires[1]
            x[a]=_combine(x[a],x[b]);z[b]=_combine(z[a],z[b])
        else:raise ValueError("Clifford only")
    return tuple(x+z)

def _apply_basis(basis,observable):
    x=z=0
    k=((observable.x&observable.z).bit_count()+2*observable.sign)%4
    for bits,offset in ((observable.x,0),(observable.z,observable.width)):
        while bits:
            bit=bits&-bits;v=basis[offset+bit.bit_length()-1];bits^=bit
            k=(k+(v.x&v.z).bit_count()+2*v.sign+2*(z&v.x).bit_count())%4
            x^=v.x;z^=v.z
    d=(k-(x&z).bit_count())%4
    if d not in (0,2):raise ArithmeticError("non-Hermitian prepared image")
    return Observable(observable.width,x,z,d//2)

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
            im=(_apply_basis(p.basis,c.after) if p.basis is not None and
                c.after.x.bit_count()+c.after.z.bit_count()<=p.program.width//2
                else propagate(p.ops,c.after))
            ok=im==c.before if c.domain=="transition" else im.x==0 and im.sign==0
            r=Report("PASS" if ok else "FAIL",p.digest,im,len(p.ops),None)
        out.append(Verdict(c.name,r.status,route.engine,p.digest,q,r.work,r))
    return tuple(out)


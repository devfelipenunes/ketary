"""Experimental Beta interface candidate, not part of the frozen Alpha.

Only staged into an explicitly versioned local candidate wheel. Mathematical
claims apply to the declared ideal bounded domain, never hardware fidelity.
"""
from dataclasses import dataclass
from fractions import Fraction
import hashlib
from .models import ProgramIR, Operation, canonical, width_check, wire_check
from .contracts import ContractIR
from .authoring_pilot import Circuit, transition
from .clean_modules import Module, verify_clean, replay_clean
from .finite_phase import phase
from .sdk_workflow import bind
from .approximate_bounds import Interval, rational
from .checked_rewrite import compile_cancel, replay as replay_cancel, RewriteEvidence

def compose_clean(left: Module, right: Module) -> Module:
    """Sequential composition under the identical declared clean subspace."""
    if type(left) is not Module or type(right) is not Module:
        raise TypeError("typed modules")
    if left.program.width != right.program.width or left.clean != right.clean:
        raise ValueError("incompatible clean boundary")
    for m in (left,right):
        report=verify_clean(m)
        if report.status!="PASS" or replay_clean(m,report)!="valid":
            raise ValueError("clean guarantee not established")
    return Module(left.program.then(right.program),left.clean)

@dataclass(frozen=True,slots=True)
class FinitePhaseFamily:
    width:int
    wire:int
    domain:tuple[int,...]
    def __post_init__(self):
        width_check(self.width);wire_check(self.wire,self.width)
        if (type(self.domain) is not tuple or not 1<=len(self.domain)<=4
                or any(type(k) is not int or k not in (0,2,4,6) for k in self.domain)
                or tuple(sorted(set(self.domain)))!=self.domain):
            raise ValueError("canonical finite Clifford phase domain")
    @property
    def intent(self):
        label="I"*(self.width-self.wire-1)+"Z"+"I"*self.wire
        return ContractIR(self.width,(transition("Z invariant",before=label,after=label),))
    @property
    def digest(self):
        return hashlib.sha256(canonical({"schema":"qcontract.experimental.phase-family/v1","width":self.width,"wire":self.wire,"domain":self.domain,"intent":self.intent.digest})).hexdigest()
    def program(self,k):
        if type(k) is not int or k not in self.domain:raise ValueError("binding outside domain")
        return phase(self.width,self.wire,k)

@dataclass(frozen=True,slots=True)
class FamilyEvidence:
    family_digest:str
    rows:tuple[tuple[int,str,bytes],...]

def certify_family(family:FinitePhaseFamily)->FamilyEvidence:
    if type(family) is not FinitePhaseFamily:raise TypeError("family")
    flow=bind(family.intent);rows=[]
    for k in family.domain:
        p=family.program(k);report=flow.verify(p);report.require(portable=True)
        if not flow.replay(p,report.evidence).established:raise ValueError("replay failed")
        rows.append((k,p.digest,report.evidence))
    return FamilyEvidence(family.digest,tuple(rows))

def replay_family(family:FinitePhaseFamily,evidence:FamilyEvidence)->bool:
    if type(family) is not FinitePhaseFamily or type(evidence) is not FamilyEvidence:return False
    rows=evidence.rows
    if evidence.family_digest!=family.digest or type(rows) is not tuple or len(rows)!=len(family.domain):return False
    flow=bind(family.intent)
    for k,row in zip(family.domain,rows):
        if type(row) is not tuple or len(row)!=3 or type(row[0]) is not int or row[0]!=k or type(row[2]) is not bytes:return False
        p=family.program(k)
        if p.digest!=row[1] or not flow.replay(p,row[2]).established:return False
    return True

def _diagonal(v):
    if type(v) is not tuple or not 1<=len(v)<=64:raise ValueError("bounded diagonal")
    for x in v:
        if type(x) is not Fraction:raise TypeError("exact rational entry")
        rational(abs(x))
    return hashlib.sha256(canonical({"schema":"qcontract.experimental.rational-diagonal/v1","entries":[[x.numerator,x.denominator] for x in v]})).hexdigest()

@dataclass(frozen=True,slots=True)
class DiagonalCertificate:
    source:str
    target:str
    maximum:Fraction

def certify_diagonal(a,b)->DiagonalCertificate:
    da,db=_diagonal(a),_diagonal(b)
    if len(a)!=len(b):raise ValueError("dimension")
    return DiagonalCertificate(da,db,rational(max(abs(x-y) for x,y in zip(a,b))))

def replay_diagonal(a,b,c)->Interval|None:
    """Exact operator norm for rational diagonal Hermitian differences only."""
    if type(c) is not DiagonalCertificate:return None
    try:
        if c.source!=_diagonal(a) or c.target!=_diagonal(b) or len(a)!=len(b):return None
        m=rational(c.maximum)
        if not all(-m<=x-y<=m for x,y in zip(a,b)) or not any(abs(x-y)==m for x,y in zip(a,b)):return None
        return Interval(m,m)
    except (ValueError,TypeError):return None

@dataclass(frozen=True,slots=True)
class PipelineEvidence:
    source:str
    intermediate:str
    target:str
    swaps:tuple[int,...]
    cancellation:RewriteEvidence

def compile_pipeline(p:ProgramIR)->tuple[ProgramIR,PipelineEvidence]:
    if type(p) is not ProgramIR:raise TypeError("program")
    ops=list(p.operations);swaps=[]
    for i in range(len(ops)-1):
        a,b=ops[i:i+2]
        if (a.wires,a.gate)>(b.wires,b.gate) and set(a.wires).isdisjoint(b.wires):
            ops[i],ops[i+1]=b,a;swaps.append(i)
    mid=ProgramIR(p.width,tuple(ops))
    out,c=compile_cancel(mid)
    return out,PipelineEvidence(p.digest,mid.digest,out.digest,tuple(swaps),c)

def replay_pipeline(p,q,e)->bool:
    if type(p) is not ProgramIR or type(q) is not ProgramIR or type(e) is not PipelineEvidence:return False
    if p.width!=q.width or (p.digest,q.digest)!=(e.source,e.target) or type(e.swaps) is not tuple or len(e.swaps)>len(p.operations):return False
    if type(e.cancellation) is not RewriteEvidence:return False
    ops=list(p.operations)
    for i in e.swaps:
        if type(i) is not int or not 0<=i<len(ops)-1:return False
        a,b=ops[i:i+2]
        if any(x==y for x in a.wires for y in b.wires):return False
        ops[i],ops[i+1]=b,a
    mid=ProgramIR(p.width,tuple(ops))
    return mid.digest==e.intermediate and replay_cancel(mid,q,e.cancellation)=="valid"

def ghz(n:int)->tuple[ProgramIR,ContractIR]:
    if type(n) is not int or not 2<=n<=8:raise ValueError("GHZ width")
    c=Circuit(n).h(0)
    claims={"coherence":"X"*n}
    for i in range(1,n):
        c.cx(0,i);label=["I"]*n;label[-1]=label[-1-i]="Z";claims[f"pair{i}"]="".join(label)
    return c.snapshot(),ContractIR.states(n,**claims)

def fanout(n:int)->tuple[ProgramIR,ContractIR]:
    if type(n) is not int or not 2<=n<=5:raise ValueError("fanout width")
    c=Circuit(n)
    claims={"control_z":("I"*(n-1)+"Z","I"*(n-1)+"Z"),"control_x":("I"*(n-1)+"X","X"*n)}
    for i in range(1,n):
        c.cx(0,i);a=["I"]*n;b=["I"]*n;a[-1]=a[-1-i]="Z";b[-1-i]="Z";claims[f"target_z{i}"]=("".join(a),"".join(b))
    return c.snapshot(),ContractIR.transitions(n,**claims)

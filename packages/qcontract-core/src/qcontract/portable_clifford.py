"""Portable, bounded evidence for exact Clifford Transition.

Independent gate checker based on multiplication of Pauli generators.
No import of the producing step function. SHA-256 binds identities;
it is not an authenticity mechanism. This is not Lean-certified.
"""
from dataclasses import dataclass
from functools import lru_cache
import json
from .models import ProgramIR, Observable, Operation, canonical, unique_object
from .contracts import Claim
from .wide_clifford import transition,admit,_image_admitted

SCHEMA="qcontract.clifford-transition-evidence/v1"
MAX_TRACE=4096
MAX_BYTES=8_000_000

def data(o):
    return [o.x,o.z,o.sign]

def read_o(width,v):
    if type(v) is not list or len(v)!=3:
        raise ValueError("observable encoding")
    return Observable(width,*v)

def multiply(a,b):
    x,z,p=a;u,v,q=b
    return x^u,z^v,(p+q+2*(z&u).bit_count())%4

def independent_step(o,op):
    # i^p X^x Z^z, replacing only generators on touched wires.
    a=1<<op.wires[0]
    b=1<<op.wires[1] if op.gate=="cx" else 0
    mask=a|b
    x,z=o.x&mask,o.z&mask
    out=(o.x&~mask,o.z&~mask,((o.x&o.z).bit_count()+2*o.sign)%4)
    if op.gate=="cx":
        gens=((a|b,0,0),(b,0,0),(0,a,0),(0,a|b,0))
        flags=(x&a,x&b,z&a,z&b)
    else:
        flags=(x&a,z&a)
        if op.gate=="h":gens=((0,a,0),(a,0,0))
        elif op.gate=="s":gens=((a,a,3),(0,a,0))
        elif op.gate=="sdg":gens=((a,a,1),(0,a,0))
        elif op.gate=="x":gens=((a,0,0),(0,a,2))
        elif op.gate=="z":gens=((a,0,2),(0,a,0))
        else:raise ValueError("non-Clifford")
    for flag,g in zip(flags,gens):
        if flag:out=multiply(out,g)
    u,v,p=out
    delta=(p-(u&v).bit_count())%4
    if delta not in (0,2):
        raise ArithmeticError("non-Hermitian image")
    return Observable(o.width,u,v,delta//2)

def validate_inputs(program,claim,max_work):
    if type(program) is not ProgramIR or type(claim) is not Claim or claim.domain!="transition":
        raise TypeError("Transition evidence only")
    claim.legacy_masks(program.width)
    if type(max_work) is not int or not 1<=max_work<=2_000_000:
        raise ValueError("logical budget")

def identity(program,claim):
    return _identity_with_digest(program,claim,program.digest)

def _identity_with_digest(program,claim,digest):
    return {"schema":SCHEMA,"program_digest":digest,
            "claim":claim.to_data(),"width":program.width}

def produce(program,claim,*,max_work=2_000_000):
    validate_inputs(program,claim,max_work)
    if len(program.operations)>MAX_TRACE:
        return None
    r=transition(program,claim.before,claim.after,max_work=max_work,certificate=True)
    if r.status not in ("PASS","FAIL"):return None
    payload={**identity(program,claim),"verdict":r.status,"trace":[data(o) for o in r.trace]}
    raw=canonical(payload)
    if len(raw)>MAX_BYTES:raise ValueError("certificate size")
    return raw

def _produce_report_object(program,claim,digest,*,max_work):
    """Private producer; digest belongs to the admitted immutable report program."""
    validate_inputs(program,claim,max_work)
    if len(program.operations)>MAX_TRACE:return None
    if not admit(program,claim.after,max_work):return None
    r=_image_admitted(program,claim.after,max_work,True,digest)
    if r.status!="PASS":return None
    payload={**_identity_with_digest(program,claim,digest),
             "verdict":"PASS" if r.image==claim.before else "FAIL","trace":[data(o) for o in r.trace]}
    if len(canonical(payload))>MAX_BYTES:raise ValueError("certificate size")
    return payload

@dataclass(frozen=True,slots=True)
class Replay:
    status:str
    verdict:str|None=None
    checked_steps:int=0

def replay(program,claim,raw,*,max_work=2_000_000):
    validate_inputs(program,claim,max_work)
    if type(raw) is not bytes or len(raw)>MAX_BYTES:
        return Replay("invalid")
    if len(program.operations)>MAX_TRACE or any(o.gate in ("t","tdg") for o in program.operations):
        return Replay("unavailable")
    try:
        obj=json.loads(raw,object_pairs_hook=unique_object)
        if type(obj) is not dict or set(obj)!={"schema","program_digest","claim","width","verdict","trace"}:
            return Replay("invalid")
        if canonical(obj)!=raw:
            return Replay("invalid")
        return _check_object(program,claim,obj,program.digest,max_work=max_work)
    except (ValueError,TypeError,RecursionError,UnicodeError,OverflowError):
        return Replay("invalid")


def _check_object(program,claim,obj,digest,*,max_work):
    """Shared semantic check, after canonical bytes and shape have been checked."""
    # Canonical bytes comparison rejects bool/int aliasing and all identity drift.
    expected=_identity_with_digest(program,claim,digest)
    if canonical({k:obj[k] for k in expected})!=canonical(expected):
        return Replay("invalid")
    trace=obj["trace"]
    if type(trace) is not list or len(trace)!=len(program.operations) or obj["verdict"] not in ("PASS","FAIL"):
        return Replay("invalid")
    if len(trace)>max_work:return Replay("exhausted")
    current=claim.after
    checked=0
    for op,row in zip(reversed(program.operations),trace):
        got=read_o(program.width,row)
        if independent_step(current,op)!=got:
            return Replay("invalid",checked_steps=checked)
        current=got;checked+=1
    want="PASS" if current==claim.before else "FAIL"
    if want!=obj["verdict"]:return Replay("invalid",checked_steps=checked)
    return Replay("valid",want,checked)


def _replay_canonical_report_child(program,claim,obj,digest,*,max_work):
    """Only for an unmodified child of a validated canonical bounded report.

    The caller checks the outer size against MAX_BYTES. With canonical compact
    JSON, the encoded child is a contiguous subtree of the outer encoding.
    This private function is not a boundary for untrusted standalone input.
    """
    validate_inputs(program,claim,max_work)
    if len(program.operations)>MAX_TRACE or any(o.gate in ("t","tdg") for o in program.operations):
        return Replay("unavailable")
    try:
        if type(obj) is not dict or set(obj)!={"schema","program_digest","claim","width","verdict","trace"}:
            return Replay("invalid")
        return _check_object(program,claim,obj,digest,max_work=max_work)
    except (ValueError,TypeError,RecursionError,UnicodeError,OverflowError):
        return Replay("invalid")


@lru_cache(maxsize=6)
def _local_table(g):
    n=2 if g=="cx" else 1;op=Operation(g,tuple(range(n)));rows=[]
    for i in range(1<<(2*n)):
        x=i&((1<<n)-1);z=i>>n
        out=independent_step(Observable(n,x,z),op)
        rows.append((out.x|(out.z<<n),out.sign))
    return tuple(rows)

@lru_cache(maxsize=6)
def _local_polynomials(g):
    """Boolean ANF from independent generator truth tables (Möbius transform)."""
    table=_local_table(g);k=4 if g=="cx" else 2
    result=[]
    for b in range(k+1):
        vals=[(new>>b)&1 if b<k else flip for new,flip in table]
        for j in range(k):
            for m in range(1<<k):
                if m&(1<<j):vals[m]^=vals[m^(1<<j)]
        result.append(tuple(tuple(j for j in range(k) if m>>j&1) for m,v in enumerate(vals) if v))
    return tuple(result)

def _table_replay_admitted(program,afters,interval=0,*,checkpoint=None):
    """Full independent gate traversal; not succinct. All columns bounded."""
    n=program.width;m=len(afters)
    if not 1<=m<=64:raise ValueError('bounded replay batch')
    allbits=(1<<m)-1
    xs=[0]*n;zs=[0]*n;signs=0
    for i,o in enumerate(afters):
        x,z,s=o.mask_for(n);bit=1<<i;signs|=s*bit
        for j in range(n):
            if x>>j&1:xs[j]|=bit
            if z>>j&1:zs[j]|=bit
    def unpack():
        x=[0]*m;z=[0]*m
        for j in range(n):
            for column,out in ((xs[j],x),(zs[j],z)):
                while column:
                    low=column&-column;out[low.bit_length()-1]|=1<<j;column^=low
        return tuple(Observable(n,a,b,signs>>i&1) for i,(a,b) in enumerate(zip(x,z,strict=True)))
    for j,op in enumerate(reversed(program.operations),1):
        wires=op.wires;k=len(wires)
        columns=tuple(xs[i] for i in wires)+tuple(zs[i] for i in wires)
        outputs=[]
        for terms in _local_polynomials(op.gate):
            value=0
            for term in terms:
                if not term:product=allbits
                else:
                    product=columns[term[0]]
                    for i in term[1:]:product &= columns[i]
                value ^= product
            outputs.append(value)
        signs ^= outputs.pop()
        for b,i in enumerate(wires):xs[i]=outputs[b];zs[i]=outputs[b+k]
        if interval and (j%interval==0 or j==len(program.operations)):
            if checkpoint is None or not checkpoint(j,unpack()):return None
    return unpack()


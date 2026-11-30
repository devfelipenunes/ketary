"""Portable, bounded evidence for exact Clifford Transition.

Independent gate checker based on multiplication of Pauli generators.
No import of the producing step function. SHA-256 binds identities;
it is not an authenticity mechanism. This is not Lean-certified.
"""
from dataclasses import dataclass
import json
from .models import ProgramIR, Observable, canonical, unique_object
from .contracts import Claim
from .wide_clifford import transition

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
    images={
        "h":((0,a,0),(a,0,0)),
        "s":((a,a,3),(0,a,0)),
        "sdg":((a,a,1),(0,a,0)),
        "x":((a,0,0),(0,a,2)),
        "z":((a,0,2),(0,a,0)),
    }
    if op.gate=="cx":
        gens=((a|b,0,0),(b,0,0),(0,a,0),(0,a|b,0))
        flags=(x&a,x&b,z&a,z&b)
    elif op.gate in images:
        gens=images[op.gate];flags=(x&a,z&a)
    else:
        raise ValueError("non-Clifford")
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
    return {"schema":SCHEMA,"program_digest":program.digest,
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
        # Canonical bytes comparison rejects bool/int aliasing and all identity drift.
        expected=identity(program,claim)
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
    except (ValueError,TypeError,RecursionError,UnicodeError,OverflowError):
        return Replay("invalid")

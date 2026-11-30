"""Experimental exact signed Pauli conjugation for wide Clifford programs.

Python arbitrary-size masks, not a native multiword tableau or sampler.
Only Transition and zero-input StateEigen semantics. Work is logical
gate visits, not CPU time. Reject non-Clifford before any evaluation.
"""
from dataclasses import dataclass
from .models import Observable,ProgramIR

MAX_WORK=2_000_000
MAX_TRACE=4096

def admit(program,observable,max_work):
    if type(program) is not ProgramIR or type(observable) is not Observable:
        raise TypeError("typed program and observable")
    observable.mask_for(program.width)
    if type(max_work) is not int or not 1<=max_work<=MAX_WORK:
        raise ValueError("logical work cap")
    return all(op.gate not in ("t","tdg") for op in program.operations)

def step(o,op):
    x,z,s=o
    a=1<<op.wires[0]
    xa,za=bool(x&a),bool(z&a)
    if op.gate=="h":
        s^=int(xa and za)
        if xa!=za:x^=a;z^=a
    elif op.gate in ("s","sdg"):
        if xa:
            s^=int(not za if op.gate=="s" else za)
            z^=a
    elif op.gate=="x":
        s^=int(za)
    elif op.gate=="z":
        s^=int(xa)
    elif op.gate=="cx":
        b=1<<op.wires[1]
        xb,zb=bool(x&b),bool(z&b)
        s^=int(xa and zb and (xb^za^True))
        if xa:x^=b
        if zb:z^=a
    else:
        raise ValueError("unsupported gate")
    return x,z,s

@dataclass(frozen=True,slots=True)
class Report:
    status:str
    program_digest:str
    image:Observable|None
    work:int
    trace:tuple[Observable,...]|None

def image(program,after,*,max_work=MAX_WORK,certificate=False):
    if type(certificate) is not bool:
        raise ValueError("certificate flag")
    if not admit(program,after,max_work):
        return Report("UNSUPPORTED",program.digest,None,0,None)
    return _image_admitted(program,after,max_work,certificate,program.digest)

def _image_admitted(program,after,max_work,certificate,digest):
    """Internal: caller has already admitted the Clifford program and observable."""
    if len(program.operations)>max_work:
        return Report("INCONCLUSIVE",digest,None,0,None)
    if certificate and len(program.operations)>MAX_TRACE:
        raise ValueError("trace cap")
    o=after.mask_for(program.width)
    trace=[]
    for op in reversed(program.operations):
        o=step(o,op)
        if certificate:trace.append(Observable(program.width,*o))
    return Report("PASS",digest,Observable(program.width,*o),len(program.operations),tuple(trace) if certificate else None)

def transition(program,before,after,*,max_work=MAX_WORK,certificate=False):
    if type(before) is not Observable:raise TypeError("Observable")
    before.mask_for(program.width)
    r=image(program,after,max_work=max_work,certificate=certificate)
    if r.status!="PASS":return r
    return Report("PASS" if r.image==before else "FAIL",r.program_digest,r.image,r.work,r.trace)

def state_eigen(program,after,*,max_work=MAX_WORK):
    r=image(program,after,max_work=max_work)
    if r.status!="PASS":return r
    return Report("PASS" if r.image.x==0 and r.image.sign==0 else "FAIL",r.program_digest,r.image,r.work,None)

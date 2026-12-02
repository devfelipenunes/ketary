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


def _batch_images_admitted(program,afters):
    """Internal bit-sliced signed Pauli propagation for admitted Clifford inputs.

    Each bit in a column corresponds to one claim. The input width and
    logical work quota are checked by the caller; no changes to accounting.
    Replay deliberately does not use this implementation.
    """
    if not 1<=len(afters)<=64:raise ValueError("batch size")
    xs=[0]*program.width;zs=[0]*program.width;sign=0
    for i,o in enumerate(afters):
        x,z,s=o.mask_for(program.width);bit=1<<i
        sign|=s*bit
        while x:
            low=x&-x;xs[low.bit_length()-1]|=bit;x^=low
        while z:
            low=z&-z;zs[low.bit_length()-1]|=bit;z^=low
    for op in reversed(program.operations):
        a=op.wires[0];x,z=xs[a],zs[a]
        if op.gate=="h":
            sign^=x&z;xs[a],zs[a]=z,x
        elif op.gate=="s":
            sign^=x&~z;zs[a]=z^x
        elif op.gate=="sdg":
            sign^=x&z;zs[a]=z^x
        elif op.gate=="x":sign^=z
        elif op.gate=="z":sign^=x
        elif op.gate=="cx":
            b=op.wires[1];u,v=xs[b],zs[b]
            sign^=x&v&~(u^z)
            xs[b]=u^x;zs[a]=z^v
        else:raise ValueError("non-Clifford")
    outputs_x=[0]*len(afters);outputs_z=[0]*len(afters)
    for wire,(x,z) in enumerate(zip(xs,zs,strict=True)):
        bit=1<<wire
        while x:
            low=x&-x;outputs_x[low.bit_length()-1]|=bit;x^=low
        while z:
            low=z&-z;outputs_z[low.bit_length()-1]|=bit;z^=low
    return tuple(Observable(program.width,x,z,(sign>>i)&1) for i,(x,z) in enumerate(zip(outputs_x,outputs_z,strict=True)))

def _prefer_batch(program,count):
    # Keep short/sparse single-query workloads on the scalar path. This
    # conservative initial threshold is evaluated by the matched benchmark.
    return count>=4 and len(program.operations)>=max(64,program.width)

"""Opt-in exact Transition route for a single contiguous diagonal T block."""
from dataclasses import dataclass
from .models import ProgramIR,Observable,Operation
from .contracts import Claim
from .wide_clifford import step

@dataclass(frozen=True,slots=True)
class StructuredDecision:
    status:str
    work:int
    reason:str

def structured_transition(program,claim,*,max_work=2_000_000):
    if type(program) is not ProgramIR or type(claim) is not Claim:raise TypeError("typed program and claim")
    claim.legacy_masks(program.width)
    if type(max_work) is not int or not 1<=max_work<=2_000_000:raise ValueError("logical budget")
    if claim.domain!="transition":return StructuredDecision("UNSUPPORTED",0,"transition only")
    n=len(program.operations)
    # Conservative charge: full admission scan, original gate visits, and
    # at most three Clifford phase operations per distinct touched wire.
    required=2*n+3*program.width
    if required>max_work:return StructuredDecision("INCONCLUSIVE",0,"logical budget")
    indices=[i for i,o in enumerate(program.operations) if o.gate in ("t","tdg")]
    if not indices or indices[-1]-indices[0]+1!=len(indices):return StructuredDecision("UNSUPPORTED",n,"single contiguous T block required")
    a,b=indices[0],indices[-1]+1
    current=claim.after.mask_for(program.width)
    for o in reversed(program.operations[b:]):current=step(current,o)
    residue={}
    for o in program.operations[a:b]:
        w=o.wires[0];residue[w]=(residue.get(w,0)+(1 if o.gate=="t" else -1))%8
    for w,k in residue.items():
        if current[0]&(1<<w) and k%2:return StructuredDecision("FAIL",required,"non-Pauli image")
        for _ in range(k//2):current=step(current,Operation("s",(w,)))
    for o in reversed(program.operations[:a]):current=step(current,o)
    return StructuredDecision("PASS" if Observable(program.width,*current)==claim.before else "FAIL",required,"exact Pauli image")

def replay_structured(program,claim,*,max_work=2_000_000):
    """Independent recomputation using generator multiplication, no producer call."""
    from .portable_clifford import independent_step
    if type(program) is not ProgramIR or type(claim) is not Claim:raise TypeError("typed program and claim")
    claim.legacy_masks(program.width)
    if type(max_work) is not int or not 1<=max_work<=2_000_000:raise ValueError("logical budget")
    if claim.domain!="transition":return StructuredDecision("UNSUPPORTED",0,"transition only")
    n=len(program.operations);required=2*n+3*program.width
    if required>max_work:return StructuredDecision("INCONCLUSIVE",0,"logical budget")
    # Independent reverse-state machine detects separated T blocks.
    phase=0;cur=claim.after;counts={};prefix=[]
    for o in reversed(program.operations):
        if o.gate in ("t","tdg"):
            if phase==2:return StructuredDecision("UNSUPPORTED",n,"single contiguous T block required")
            phase=1;w=o.wires[0];counts[w]=counts.get(w,0)+(1 if o.gate=="t" else -1)
        elif phase==0:cur=independent_step(cur,o)
        else:phase=2;prefix.append(o)
    if not counts:return StructuredDecision("UNSUPPORTED",n,"single contiguous T block required")
    if any(cur.x&(1<<w) and k%2 for w,k in counts.items()):
        return StructuredDecision("FAIL",required,"non-Pauli image")
    for w,k in counts.items():
        for _ in range((k%8)//2):cur=independent_step(cur,Operation("s",(w,)))
    for o in prefix:cur=independent_step(cur,o)
    return StructuredDecision("PASS" if cur==claim.before else "FAIL",required,"exact Pauli image")

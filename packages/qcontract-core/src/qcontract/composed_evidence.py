"""Bounded sequential composition of two exact Transition certificates.

The intermediate observable must match in sign, width and support.
Only two individually replayed PASS results justify the composed claim.
This is a Python implementation of the abstract composition rule,
not a formal refinement proof of this implementation.
"""
from dataclasses import dataclass
from .models import ProgramIR
from .contracts import Claim
from .portable_clifford import replay

@dataclass(frozen=True,slots=True)
class Composition:
    status:str
    program:ProgramIR|None=None
    claim:Claim|None=None
    checked_steps:int=0

def compose(first,left,left_raw,second,right,right_raw,*,name="composed",max_work=2_000_000):
    if type(first) is not ProgramIR or type(second) is not ProgramIR or first.width!=second.width:
        raise ValueError("same-width programs required")
    if type(left) is not Claim or type(right) is not Claim or left.domain!="transition" or right.domain!="transition":
        raise ValueError("Transition claims required")
    if type(max_work) is not int or not 1<=max_work<=2_000_000:
        raise ValueError("logical work")
    left.legacy_masks(first.width);right.legacy_masks(second.width)
    if left.after!=right.before:
        return Composition("invalid")
    combined=first.then(second)
    target=Claim(name,"transition",right.after,left.before)
    a=replay(first,left,left_raw,max_work=max_work)
    if a.status!="valid":return Composition(a.status,checked_steps=a.checked_steps)
    if a.verdict!="PASS":return Composition("invalid",checked_steps=a.checked_steps)
    remaining=max_work-a.checked_steps
    if not remaining:
        # Replay requires positive budget even for zero-step certificates.
        return Composition("exhausted",checked_steps=a.checked_steps)
    b=replay(second,right,right_raw,max_work=remaining)
    used=a.checked_steps+b.checked_steps
    if b.status!="valid":return Composition(b.status,checked_steps=used)
    if b.verdict!="PASS":return Composition("invalid",checked_steps=used)
    return Composition("valid",combined,target,used)

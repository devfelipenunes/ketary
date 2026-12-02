"""Shared bounded reference admission; structural caps, not CPU or RSS limits."""
from dataclasses import dataclass
from .models import ProgramIR
from .contracts import ContractIR
from .domains import NamedDomain,Equivalent,RelativeAction

@dataclass(frozen=True,slots=True)
class Admission:
    references:tuple[tuple[str,ProgramIR],...]
    source_operations:int
    reference_operations:int
    @property
    def total_operations(self):return self.source_operations+self.reference_operations

def admit_references(program,plan,references=None,*,max_preparation_operations=200_000):
    if type(program) is not ProgramIR or type(plan) is not ContractIR or program.width!=plan.width:raise ValueError("matching typed inputs")
    if type(max_preparation_operations) is not int or not 0<=max_preparation_operations<=200_000:raise ValueError("preparation cap")
    if references is None:references={}
    if type(references) is not dict or len(references)>64:raise ValueError("bounded references")
    required={c.specification.reference.program_digest for c in plan.claims if type(c) is NamedDomain and type(c.specification) in (Equivalent,RelativeAction)}
    # Freeze caller mapping, reject extraneous entries, validate sizes before hashing.
    snapshot=dict(references)
    if set(snapshot)!=required:raise ValueError("missing or unexpected reference")
    total=0
    for key in sorted(required):
        r=snapshot[key]
        if type(r) is not ProgramIR or r.width!=program.width:raise ValueError("reference type or width")
        total+=len(r.operations)
        if total>100_000:raise ValueError("reference operation cap")
    if len(program.operations)+total>max_preparation_operations:raise ValueError("combined preparation operation cap")
    for key in sorted(required):
        if snapshot[key].digest!=key:raise ValueError("reference identity")
    return Admission(tuple(sorted(snapshot.items())),len(program.operations),total)

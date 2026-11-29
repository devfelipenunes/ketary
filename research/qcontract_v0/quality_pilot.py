"""Exact scoped satisfiability of simultaneous signed Pauli +1 eigenconditions.

Checks existence of a common eigenspace, not reachability by a particular
program. Ignores no other domains: rejects mixed plans explicitly.
"""
from dataclasses import dataclass
from .contracts import ContractIR, Claim


@dataclass(frozen=True,slots=True)
class Quality:
    consistent:bool
    rank:int|None
    dimension:int
    redundant:tuple[str,...]
    conflict:tuple[str,...]


def multiply(a,b):
    x,z,p=a; u,v,q=b
    return x^u,z^v,(p+q+2*(z&u).bit_count())%4


def analyze(plan:ContractIR)->Quality:
    if type(plan) is not ContractIR:
        raise TypeError("ContractIR")
    if any(type(c) is not Claim or c.domain!="state-eigen" for c in plan.claims):
        raise ValueError("only simultaneous state-eigen claims supported")
    n=plan.width
    rows=[]
    for c in plan.claims:
        o=c.after
        x,z,s=o.mask_for(n)
        rows.append((c.name,x,z,((x&z).bit_count()+2*s)%4))
    for i,(name,x,z,p) in enumerate(rows):
        for other,u,v,q in rows[:i]:
            if ((x&v).bit_count()+(z&u).bit_count())%2:
                return Quality(False,None,0,(),(other,name))
    basis={}
    redundant=[]
    for name,x,z,p in rows:
        row=(x,z,p); used={name}
        while row[0] or row[1]:
            key=(row[0]|(row[1]<<n)).bit_length()-1
            if key not in basis:
                basis[key]=(row,frozenset(used))
                break
            prev,origins=basis[key]
            row=multiply(row,prev)
            used.symmetric_difference_update(origins)
        else:
            if row[2]==2:
                return Quality(False,None,0,tuple(redundant),tuple(sorted(used)))
            if row[2]!=0:
                raise ArithmeticError("non-Hermitian relation")
            redundant.append(name)
    return Quality(True,len(basis),1<<(n-len(basis)),tuple(redundant),())

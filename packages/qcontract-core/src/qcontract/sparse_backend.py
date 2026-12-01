"""Bounded sparse numerical execution for wide, low-support circuits.

No approximate amplitude pruning. Resource exhaustion is explicit; no
partial state is returned. Not a general 1024-qubit simulator or proof.
"""
from dataclasses import dataclass
from math import isclose, sqrt
from random import Random
from .models import ProgramIR, Observable

MAX_SUPPORT = 65_536
MAX_WORK = 4_000_000
MAX_SHOTS = 100_000
MAX_OUTPUT_BITS = 8_000_000


class ResourceLimit(RuntimeError):
    """Execution could not finish inside its configured resource envelope."""


def bounded(value,cap,name):
    if type(value) is not int or not 1 <= value <= cap:
        raise ValueError(name)


@dataclass(frozen=True,slots=True)
class SparseResult:
    program_digest: str
    width: int
    amplitudes: tuple[tuple[int,complex],...]
    work: int
    peak_support: int

    def expectation(self,observable):
        if type(observable) is not Observable:
            raise TypeError("Observable required")
        x,z,sign=observable.mask_for(self.width)
        state=dict(self.amplitudes)
        phase=(1j)**((x&z).bit_count())*(-1)**sign
        value=sum(state.get(i^x,0j).conjugate()*a*phase*(-1)**((i&z).bit_count())
                  for i,a in self.amplitudes)
        if abs(value.imag)>1e-10:
            raise ArithmeticError("nonreal expectation")
        return value.real

    def sample(self,shots,*,seed):
        bounded(shots,MAX_SHOTS,"shots")
        if type(seed) is not int:
            raise ValueError("explicit integer seed")
        if min(shots,len(self.amplitudes))*self.width>MAX_OUTPUT_BITS:
            raise ResourceLimit("sample output cap")
        indices,amps=zip(*self.amplitudes)
        counts={}
        for i in Random(seed).choices(indices,weights=tuple(abs(a)**2 for a in amps),k=shots):
            counts[i]=counts.get(i,0)+1
        return {format(i,f"0{self.width}b"):c for i,c in sorted(counts.items())}


def run_sparse(program,*,max_support=MAX_SUPPORT,max_work=MAX_WORK):
    if type(program) is not ProgramIR:
        raise TypeError("ProgramIR required")
    bounded(max_support,MAX_SUPPORT,"support")
    bounded(max_work,MAX_WORK,"work")
    h=1/sqrt(2)
    phases={"s":1j,"sdg":-1j,"z":-1,"t":complex(h,h),"tdg":complex(h,-h)}
    state={0:1+0j}
    work=0
    peak=1
    for op in program.operations:
        cost=len(state)*(2 if op.gate=="h" else 1)
        if cost>max_work-work:
            raise ResourceLimit("logical work exhausted")
        work+=cost
        a=1<<op.wires[0]
        if op.gate=="h":
            # Preflight the union of paired basis states before allocating
            # the next amplitude map. Conservative: cancellation may reduce it.
            pairs={i&~a for i in state}
            if 2*len(pairs)>max_support:
                raise ResourceLimit("support cap")
            out={}
            for i in pairs:
                x,y=state.get(i,0j),state.get(i|a,0j)
                u,v=(x+y)*h,(x-y)*h
                if u!=0:out[i]=u
                if v!=0:out[i|a]=v
            state=out
        elif op.gate=="cx":
            b=1<<op.wires[1]
            state={i^b if i&a else i:v for i,v in state.items()}
        elif op.gate=="x":
            state={i^a:v for i,v in state.items()}
        else:
            p=phases[op.gate]
            # Phase gates preserve keys, support and iteration order. No
            # additional amplitude map is needed; keep the same multiplication.
            for i,v in state.items():
                if i&a:state[i]=v*p
        peak=max(peak,len(state))
    if not isclose(sum(abs(v)**2 for v in state.values()),1,abs_tol=1e-10,rel_tol=0):
        raise ArithmeticError("state norm")
    return SparseResult(program.digest,program.width,tuple(sorted(state.items())),work,peak)

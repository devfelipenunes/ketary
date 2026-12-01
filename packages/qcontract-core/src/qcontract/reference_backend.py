"""Bounded numerical reference backend for ProgramIR; never exact proof."""
from dataclasses import dataclass
import math
import random
from .models import ProgramIR, Observable

MAX_WIDTH = 12
MAX_AMPLITUDE_UPDATES = 4_000_000
MAX_SHOTS = 100_000


@dataclass(frozen=True, slots=True)
class Result:
    program_digest: str
    width: int
    amplitudes: tuple[complex, ...]

    def probabilities(self):
        return tuple(abs(a)**2 for a in self.amplitudes)

    def expectation(self, observable):
        if type(observable) is not Observable:
            raise TypeError("Observable required")
        x,z,sign = observable.mask_for(self.width)
        phase = (1j)**((x & z).bit_count()) * (-1)**sign
        value = sum(self.amplitudes[i ^ x].conjugate() * a * phase
                    * (-1)**((i & z).bit_count())
                    for i,a in enumerate(self.amplitudes))
        if abs(value.imag) > 1e-10:
            raise ArithmeticError("unexpected imaginary expectation")
        return value.real

    def sample(self, shots, *, seed):
        if type(shots) is not int or not 1 <= shots <= MAX_SHOTS:
            raise ValueError("shots outside reference cap")
        if type(seed) is not int:
            raise ValueError("explicit integer seed required")
        rng = random.Random(seed)
        samples = rng.choices(range(len(self.amplitudes)), weights=self.probabilities(), k=shots)
        counts = {}
        for i in samples:
            key = format(i, f"0{self.width}b")
            counts[key] = counts.get(key,0)+1
        return counts


def run(program):
    if type(program) is not ProgramIR:
        raise TypeError("ProgramIR required")
    n = program.width
    if n > MAX_WIDTH or len(program.operations)*(1 << n) > MAX_AMPLITUDE_UPDATES:
        raise ValueError("reference execution resource cap")
    size = 1 << n
    state = [0j]*size
    state[0] = 1+0j
    h = 1/math.sqrt(2)
    phases = {"s":1j,"sdg":-1j,"z":-1,"t":complex(h,h),"tdg":complex(h,-h)}
    # The measured small-width path is faster with simple index predicates.
    # Keep it unchanged for n<6; block traversal is an explicit larger-width strategy.
    if n < 6:
        for op in program.operations:
            a = 1 << op.wires[0]
            if op.gate == "cx":
                b = 1 << op.wires[1]
                for i in range(size):
                    if i & a and not i & b:
                        j = i | b
                        state[i],state[j] = state[j],state[i]
            elif op.gate in ("h","x"):
                for i in range(size):
                    if not i & a:
                        j = i | a
                        x,y = state[i],state[j]
                        state[i],state[j] = ((x+y)*h,(x-y)*h) if op.gate=="h" else (y,x)
            else:
                p = phases[op.gate]
                for i in range(size):
                    if i & a:
                        state[i] *= p
    else:
        for op in program.operations:
            a = 1 << op.wires[0]
            if op.gate == "cx":
                b = 1 << op.wires[1]
                # Visit exactly the control=1,target=0 pairs in ascending order.
                low,high=min(a,b),max(a,b)
                for base in range(0,size,2*high):
                    for middle in range(0,high,2*low):
                        start=base+middle+a
                        for i in range(start,start+low):
                            j=i|b
                            state[i],state[j]=state[j],state[i]
            elif op.gate in ("h","x"):
                for base in range(0,size,2*a):
                    for i in range(base,base+a):
                        j=i|a
                        x,y=state[i],state[j]
                        state[i],state[j]=((x+y)*h,(x-y)*h) if op.gate=="h" else (y,x)
            else:
                p = phases[op.gate]
                for base in range(a,size,2*a):
                    for i in range(base,base+a):
                        state[i]*=p
    if not math.isclose(sum(abs(a)**2 for a in state),1,abs_tol=1e-10,rel_tol=0):
        raise ArithmeticError("state norm")
    return Result(program.digest,n,tuple(state))

"""Exact finite phase binding. Units are integer multiples of pi/4.

P(k)=diag(1, exp(i*k*pi/4)); not RZ(k*pi/4). No global-phase
equivalence substitution and no arbitrary angle approximation.
"""
from .models import ProgramIR,Operation,width_check,wire_check

def phase(width,wire,k):
    width_check(width);wire_check(wire,width)
    if type(k) is not int or abs(k)>2**31-1:raise ValueError("integer pi/4 multiple")
    table=((),("t",),("s",),("s","t"),("z",),("z","t"),("sdg",),("tdg",))
    return ProgramIR(width,tuple(Operation(g,(wire,)) for g in table[k%8]))

def controlled_phase(width,control,target,k):
    width_check(width);wire_check(control,width);wire_check(target,width)
    if control==target:raise ValueError("aliased wires")
    if type(k) is not int or abs(k)>2**31-1 or k%2:raise ValueError("controlled phase requires even pi/4 multiple")
    if k%8==0:return ProgramIR(width)
    half=k//2
    cx=ProgramIR(width,(Operation("cx",(control,target)),))
    return phase(width,control,half).then(phase(width,target,half)).then(cx).then(phase(width,target,-half)).then(cx)

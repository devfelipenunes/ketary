"""Certified operator-norm bound for difference of two signed Paulis.

The norm is exactly 0, sqrt(2), or 2. This is a restricted algebraic
result, not a general approximate circuit verifier.
"""
from fractions import Fraction
from math import isqrt
from .models import Observable,ProgramIR
from .contracts import Claim
from .approximate_bounds import Interval
from .portable_clifford import replay,produce
from .wide_clifford import image

def pauli_difference(a,b,*,bits=32):
    if type(a) is not Observable or type(b) is not Observable or a.width!=b.width:
        raise ValueError("same-width observables")
    if type(bits) is not int or not 1<=bits<=64:raise ValueError("precision")
    if a==b:return Interval(Fraction(0),Fraction(0))
    anti=((a.x&b.z).bit_count()+(a.z&b.x).bit_count())%2
    if not anti:return Interval(Fraction(2),Fraction(2))
    # Integer square root provides a rigorous enclosure, not a floating estimate.
    scale=1<<bits
    q=isqrt(2*scale*scale)
    return Interval(Fraction(q,scale),Fraction(q+1,scale))

def produce_image(program,observable,*,max_work=2_000_000):
    r=image(program,observable,max_work=max_work)
    if r.status!="PASS":return None
    claim=Claim("image","transition",observable,r.image)
    raw=produce(program,claim,max_work=max_work)
    return None if raw is None else (r.image,raw)

def replay_bound(program,claim,actual,raw,*,bits=32,max_work=2_000_000):
    if type(program) is not ProgramIR or type(claim) is not Claim or claim.domain!="transition":
        raise ValueError("Transition required")
    claim.legacy_masks(program.width)
    if type(actual) is not Observable or actual.width!=program.width:
        raise ValueError("image width")
    r=replay(program,Claim("image","transition",claim.after,actual),raw,max_work=max_work)
    if r.status!="valid":return r.status,None
    if r.verdict!="PASS":return "invalid",None
    return "valid",pauli_difference(actual,claim.before,bits=bits)

def replay_state(program,claim,actual,raw,*,max_work=2_000_000):
    if type(program) is not ProgramIR or type(claim) is not Claim or claim.domain!="state-eigen":
        raise ValueError("StateEigen required")
    claim.legacy_masks(program.width)
    if type(actual) is not Observable or actual.width!=program.width:
        raise ValueError("image width")
    r=replay(program,Claim("image","transition",claim.after,actual),raw,max_work=max_work)
    if r.status!="valid":return r.status,None
    if r.verdict!="PASS":return "invalid",None
    return "valid","PASS" if actual.x==0 and actual.sign==0 else "FAIL"

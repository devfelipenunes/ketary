"""Exact rational bookkeeping for certified error-bound composition.

This module does not produce or authenticate the input bounds. They must
already have been established for the same norm and compatible semantics.
"""
from dataclasses import dataclass
from fractions import Fraction

def rational(x):
    if type(x) is not Fraction or x<0 or max(x.numerator.bit_length(),x.denominator.bit_length())>256:
        raise ValueError("bounded nonnegative rational required")
    return x

@dataclass(frozen=True,slots=True)
class Interval:
    lower:Fraction
    upper:Fraction
    def __post_init__(self):
        rational(self.lower);rational(self.upper)
        if self.lower>self.upper:raise ValueError("reversed interval")
    def classify(self,eps):
        rational(eps)
        if self.upper<=eps:return "PASS"
        if self.lower>eps:return "FAIL"
        return "INCONCLUSIVE"

def compose_operator_error(first,second):
    """Triangle bound for U†BU-A and V†CV-B under unitary conjugation.
    Requires externally established bounds on the same operator norm,
    unitary U and V, and exactly matching intermediate observable B.
    Only the sum of upper bounds is inferred; lower bound is zero.
    """
    if type(first) is not Interval or type(second) is not Interval:
        raise TypeError("interval")
    return Interval(Fraction(0),first.upper+second.upper)

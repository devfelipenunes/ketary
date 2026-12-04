"""Research-only identity-bound rational operator error composition.
Input intervals are trusted premises, not certificates of physical error.
"""
import json
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
from qcontract.approximate_bounds import Interval, compose_operator_error

@dataclass(frozen=True)
class Premise:
    source:str
    target:str
    norm:str
    interval:Interval
    def __post_init__(self):
        if any(type(x) is not str or len(x)!=64 or any(c not in "0123456789abcdef" for c in x) for x in (self.source,self.target)):raise ValueError("identity")
        if self.norm!="operator-exact-phase" or type(self.interval) is not Interval:raise ValueError("norm/interval")
def combine(a,b):
    if type(a) is not Premise or type(b) is not Premise or a.target!=b.source or a.norm!=b.norm:raise ValueError("incompatible premise")
    return Premise(a.source,b.target,a.norm,compose_operator_error(a.interval,b.interval))
def main():
    values=tuple(F(x,8) for x in range(-8,9))
    count=0
    for a,b,c in product(values,repeat=3):
        # Scalar Hermitian operators (identity unitaries): analytic exact oracle.
        l=abs(b-a);r=abs(c-b);actual=abs(c-a)
        first=Premise("a"*64,"b"*64,"operator-exact-phase",Interval(l,l))
        second=Premise("b"*64,"c"*64,"operator-exact-phase",Interval(r,r))
        combined=combine(first,second)
        assert combined.interval.lower<=actual<=combined.interval.upper
        assert combined.interval.classify(l+r)=="PASS"
        count+=1
    a=Premise("a"*64,"b"*64,"operator-exact-phase",Interval(F(1,8),F(1,4)))
    assert a.interval.classify(F(0))=="FAIL" and a.interval.classify(F(1,8))=="INCONCLUSIVE"
    for fn in (lambda:combine(a,a),lambda:Interval(F(1),F(0)),lambda:Interval(F(0),0.1),lambda:Interval(F(0),F(1<<257)),lambda:Premise("a"*64,"b"*64,"other",a.interval)):
        try:fn()
        except (ValueError,TypeError):pass
        else:raise AssertionError("invalid premise")
    print(json.dumps({"scope":"conditional rational arithmetic; no premise authentication or arbitrary rotation certificate","analytic_cases":count,"negative_controls":5}))
if __name__=="__main__":main()

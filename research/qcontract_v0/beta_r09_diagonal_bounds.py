"""Exact rational diagonal Hermitian difference norm; scoped certificate."""
import json,hashlib
from dataclasses import dataclass,replace
from fractions import Fraction as F
from itertools import product
from qcontract.models import canonical
from qcontract.approximate_bounds import rational,Interval
def validate(v):
    if type(v) is not tuple or not 1<=len(v)<=64:raise ValueError("bounded diagonal")
    for x in v:
        if type(x) is not F:raise TypeError("rational diagonal")
        rational(abs(x))
def digest(v):
    validate(v)
    return hashlib.sha256(canonical([[x.numerator,x.denominator] for x in v])).hexdigest()
@dataclass(frozen=True)
class Certificate:
    source:str
    target:str
    maximum:F
def produce(a,b):
    validate(a);validate(b)
    if len(a)!=len(b):raise ValueError("dimension")
    return Certificate(digest(a),digest(b),rational(max(abs(x-y) for x,y in zip(a,b))))
def replay(a,b,c):
    if type(c) is not Certificate or c.source!=digest(a) or c.target!=digest(b) or len(a)!=len(b):return False
    rational(c.maximum)
    # Each diagonal basis vector attains its absolute diagonal difference;
    # all differences bounded and one witness attaining the claimed maximum.
    return all(-c.maximum<=x-y<=c.maximum for x,y in zip(a,b)) and any(abs(x-y)==c.maximum for x,y in zip(a,b))
def main():
    values=tuple(F(i,4) for i in range(-4,5))
    count=0
    for a,b,c,d in product(values,repeat=4):
        x,y=(a,b),(c,d);cert=produce(x,y)
        assert replay(x,y,cert)
        assert cert.maximum==max(abs(a-c),abs(b-d))
        assert Interval(cert.maximum,cert.maximum).classify(cert.maximum)=="PASS"
        assert not replay(x,y,replace(cert,maximum=cert.maximum+1))
        count+=1
    print(json.dumps({"scope":"exact norm of rational diagonal difference; no arbitrary unitary or hardware claim","analytic_cases":count,"overstatement_controls":count}))
if __name__=="__main__":main()

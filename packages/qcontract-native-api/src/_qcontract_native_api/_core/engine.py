"""Research-only exact Pauli transition engine, no public API or formal proof."""


from dataclasses import dataclass, asdict


import hashlib


import json


SCOPE="Exact signed Pauli conjugation U^dagger post U = pre; admitted gate alphabet only; global circuit phase irrelevant"


def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def valid_pauli(p,n):
    if type(p) is not tuple or len(p)!=3 or any(type(x) is not int for x in p) or not 0<=p[0]<1<<n or not 0<=p[1]<1<<n or p[2] not in (0,1):
        raise ValueError("signed Pauli")


@dataclass(frozen=True)
class Obligation:
    pre: tuple
    post: tuple


@dataclass(frozen=True)
class Witness:
    axes: tuple
    signs: tuple
    numerator: tuple
    denominator_power: int


@dataclass(frozen=True)
class Report:
    status: str
    method: str
    circuit_id: str
    obligation_id: str
    scope: str
    reason: str
    witness: Witness|None=None
    def require(self):
        if self.status!="PASS":raise AssertionError(self.status+": "+self.reason)
        return self


def _add(d,key,a,b):
    u,v=d.get(key,(0,0));p=(u+a,v+b)
    if p==(0,0):d.pop(key,None)
    else:d[key]=p


def difference(terms,k,pre):
    d={(x,z):(a,b) for x,z,a,b in terms}
    _add(d,(pre[0],pre[1]),-((-1)**pre[2])*(1<<k),0)
    return d


def product_witness(n,d,k):
    """A nonzero Pauli polynomial has a nonzero product-state expectation.
    Choose local axes supporting one nonzero monomial, then condition signs
    without eliminating the nonzero polynomial. All arithmetic exact.
    """
    if not d:raise ValueError("zero difference")
    x,z=next(iter(d))
    axes=tuple("IZXY"[2*((x>>i)&1)+((z>>i)&1)] if (x|z)&(1<<i) else "Z" for i in range(n))
    ax=sum((a in "XY")<<i for i,a in enumerate(axes))
    az=sum((a in "ZY")<<i for i,a in enumerate(axes))
    poly={}
    for (x,z),(a,b) in d.items():
        mask=x|z
        if ((x^ax)|(z^az))&mask:continue
        _add(poly,mask,a,b)
    assert poly
    signs=[]
    for i in range(n):
        bit=1<<i
        def reduce(s):
            out={}
            for mask,(a,b) in poly.items():
                mul=s if mask&bit else 1
                _add(out,mask&~bit,mul*a,mul*b)
            return out
        plus=reduce(1)
        if plus:signs.append(1);poly=plus
        else:signs.append(-1);poly=reduce(-1)
        assert poly
    assert set(poly)=={0}
    return Witness(axes,tuple(signs),poly[0],k)


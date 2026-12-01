"""Round 18 research-only contracts. Exact and numerical scopes never mix."""


from dataclasses import dataclass


from fractions import Fraction


from math import lcm


from .facade17 import signed


from .consolidated12 import Engine


from .native9 import bounds


from .sparse import BudgetExceeded


from .engine import product_witness


@dataclass(frozen=True)
class SumReport:
    status: str
    scope: str
    residual: tuple
    witness: object
    work: int


def admit_sum(n, terms):
    if type(terms) is not tuple or not 1 <= len(terms) <= 64:
        raise ValueError("bounded tuple of rational Pauli terms")
    out = {}
    for term in terms:
        if type(term) is not tuple or len(term) != 2:
            raise ValueError("term")
        p, c = term
        if type(c) is not Fraction or max(c.numerator.bit_length(), c.denominator.bit_length()) > 64:
            raise ValueError("bounded rational coefficients")
        x,z,s = signed(p,n)
        key = x,z
        out[key] = out.get(key,Fraction(0)) + (-1 if s else 1)*c
    return {p:c for p,c in out.items() if c}


def exact_sum(engine, pre, post, *, max_terms=4096, max_work=2_000_000):
    """U† B U = A for rational Hermitian Pauli sums, exact Q(sqrt(2)).
    Work counts term admission, native term visits, merges and witness upper bound;
    it is not a bound on wall-clock, allocator bytes or integer bit operations.
    """
    if type(engine) is not Engine: raise TypeError("prepared engine")
    bounds(max_terms,max_work)
    n=engine.session.width
    a,b=admit_sum(n,pre),admit_sum(n,post)
    scope="Exact rational Pauli-sum equality under admitted Clifford+T snapshot"
    work=len(pre)+len(post)
    def inc():
        return SumReport("INCONCLUSIVE",scope,(),None,min(work,max_work))
    if work>max_work or len(a)>max_terms or len(b)>max_terms:return inc()
    d={p:(-c,Fraction(0)) for p,c in a.items()}
    for p,c in sorted(b.items()):
        if work>=max_work:return inc()
        try:
            r=engine.session.propagate((*p,0),max_terms=max_terms,max_work=max_work-work)
        except BudgetExceeded:
            return SumReport("INCONCLUSIVE",scope,(),None,max_work)
        work+=r.work+len(r.terms)
        if work>max_work:return inc()
        for x,z,u,v in r.terms:
            k=x,z; old=d.get(k,(Fraction(0),Fraction(0)))
            value=(old[0]+c*Fraction(u,1<<r.denominator_power),
                   old[1]+c*Fraction(v,1<<r.denominator_power))
            if value==(0,0):d.pop(k,None)
            else:d[k]=value
            if len(d)>max_terms:return inc()
    if not d:return SumReport("PASS",scope,(),None,work)
    # Reserve conservative work for sign conditioning in the existing witness.
    work+=(2*n+3)*len(d)
    if work>max_work:return inc()
    den=lcm(*(f.denominator for pair in d.values() for f in pair))
    w=product_witness(n,{p:tuple(int(f*den) for f in pair) for p,pair in d.items()},0)
    witness=(w.axes,w.signs,tuple(Fraction(v,den) for v in w.numerator))
    return SumReport("FAIL",scope,tuple(sorted(d.items())),witness,work)


"""Immutable Python data models for the eight additional admitted domains.

These are data specifications, not new verification algorithms. Reference
programs are identified by digest and must be resolved and checked by a
future bridge. Validation of a plan is independent of Qiskit.
"""
from dataclasses import dataclass
from fractions import Fraction
from .models import Observable, width_check, wire_check


def check_name(name):
    if (type(name) is not str or not 1 <= len(name) <= 96
            or name != name.strip() or not name.isprintable()):
        raise ValueError("claim name")


def observable(o, n):
    if type(o) is not Observable:
        raise TypeError("Observable required")
    o.mask_for(n)


def obs_data(o):
    return {"width":o.width,"x":o.x,"z":o.z,"sign":o.sign}


def read_obs(o):
    if type(o) is not dict or set(o)!={"width","x","z","sign"}:
        raise ValueError("observable fields")
    return Observable(**o)


def ancillas(wires,n):
    if type(wires) is not tuple or not 1 <= len(wires) <= n:
        raise ValueError("nonempty ancillas")
    for w in wires:
        wire_check(w,n)
    if len(set(wires))!=len(wires):
        raise ValueError("duplicate ancilla")


def fraction(value,bits=64):
    if type(value) is not Fraction or max(abs(value.numerator).bit_length(),value.denominator.bit_length())>bits:
        raise ValueError("bounded exact rational")
    return [value.numerator,value.denominator]


def read_fraction(value):
    if type(value) is not list or len(value)!=2 or any(type(x) is not int for x in value) or value[1]<=0:
        raise ValueError("rational pair")
    if max(abs(value[0]).bit_length(), value[1].bit_length())>257:
        raise ValueError("rational cap")
    f=Fraction(*value)
    if [f.numerator,f.denominator]!=value:
        raise ValueError("noncanonical rational")
    return f


@dataclass(frozen=True, slots=True)
class Reference:
    width: int
    program_digest: str
    def __post_init__(self):
        width_check(self.width)
        if (type(self.program_digest) is not str or len(self.program_digest)!=64
                or any(c not in "0123456789abcdef" for c in self.program_digest)):
            raise ValueError("canonical program digest")


@dataclass(frozen=True, slots=True)
class Dyadic:
    a: int
    b: int
    exponent: int
    def __post_init__(self):
        if any(type(x) is not int or abs(x).bit_length()>1024 for x in (self.a,self.b)):
            raise ValueError("exact coefficient cap")
        if type(self.exponent) is not int or not 0<=self.exponent<=1024:
            raise ValueError("exponent cap")
        if self.exponent and self.a%2==self.b%2==0:
            raise ValueError("noncanonical dyadic")


@dataclass(frozen=True, slots=True)
class CleanInput:
    ancillas: tuple[int,...]


@dataclass(frozen=True, slots=True)
class RelativeAction:
    reference: Reference
    ancillas: tuple[int,...]


@dataclass(frozen=True, slots=True)
class Equivalent:
    reference: Reference
    strict: bool=False


@dataclass(frozen=True, slots=True)
class Separable:
    cut: int


@dataclass(frozen=True, slots=True)
class ZBranch:
    wire: int
    outcome: int
    observable: Observable
    probability: Dyadic
    expectation: Dyadic


@dataclass(frozen=True, slots=True)
class SumTransition:
    pre: tuple[tuple[Observable,Fraction],...]
    post: tuple[tuple[Observable,Fraction],...]


@dataclass(frozen=True, slots=True)
class NoiseAfter:
    pre: Observable
    post: Observable
    entries: tuple[tuple[Observable,int],...]
    denominator: int
    coefficient: Fraction=Fraction(1)


@dataclass(frozen=True, slots=True)
class Correctable:
    stabilizers: tuple[Observable,...]
    errors: tuple[Observable,...]


SPEC_TYPES = {
    "clean-input": CleanInput, "relative-action": RelativeAction,
    "equivalent": Equivalent, "separable": Separable, "z-branch": ZBranch,
    "sum-transition": SumTransition, "noise-after": NoiseAfter,
    "correctable": Correctable,
}
TYPE_NAMES = {v:k for k,v in SPEC_TYPES.items()}


def validate(spec,n):
    width_check(n)
    t=type(spec)
    if t in (CleanInput,RelativeAction):
        ancillas(spec.ancillas,n)
    if t in (RelativeAction,Equivalent):
        if type(spec.reference) is not Reference or spec.reference.width!=n:
            raise ValueError("reference width")
    if t is Equivalent and type(spec.strict) is not bool:
        raise ValueError("strict flag")
    if t is Separable and (type(spec.cut) is not int or not 0<spec.cut<(1<<n)-1):
        raise ValueError("nontrivial bipartition")
    if t is ZBranch:
        wire_check(spec.wire,n)
        if type(spec.outcome) is not int or spec.outcome not in (0,1):
            raise ValueError("branch outcome")
        observable(spec.observable,n)
        if type(spec.probability) is not Dyadic or type(spec.expectation) is not Dyadic:
            raise ValueError("exact branch coefficients")
    if t is SumTransition:
        for terms in (spec.pre,spec.post):
            if type(terms) is not tuple or not 1<=len(terms)<=64:
                raise ValueError("sum terms")
            for item in terms:
                if type(item) is not tuple or len(item)!=2:
                    raise ValueError("term")
                observable(item[0],n);fraction(item[1])
    if t is NoiseAfter:
        observable(spec.pre,n);observable(spec.post,n)
        if type(spec.denominator) is not int or not 1<=spec.denominator<=65536:
            raise ValueError("noise denominator")
        if type(spec.entries) is not tuple or not 1<=len(spec.entries)<=16:
            raise ValueError("noise entries")
        total=0
        for entry in spec.entries:
            if type(entry) is not tuple or len(entry)!=2:
                raise ValueError("noise entry")
            p,w=entry
            observable(p,n)
            if type(w) is not int or not 0<=w<=spec.denominator:
                raise ValueError("noise weight")
            total+=w
        if total!=spec.denominator:
            raise ValueError("probability mass")
        fraction(spec.coefficient,257)
        if abs(spec.coefficient)>1:
            raise ValueError("noise coefficient")
    if t is Correctable:
        if (type(spec.stabilizers) is not tuple or not 1<=len(spec.stabilizers)<=n
                or type(spec.errors) is not tuple or not 1<=len(spec.errors)<=128):
            raise ValueError("code bounds")
        for p in spec.stabilizers+spec.errors:
            observable(p,n)
        basis={}
        for i,p in enumerate(spec.stabilizers):
            if any(((p.x&q.z).bit_count()+(p.z&q.x).bit_count())%2 for q in spec.stabilizers[:i]):
                raise ValueError("noncommuting stabilizers")
            v=p.x|(p.z<<n)
            while v and v.bit_length()-1 in basis:
                v^=basis[v.bit_length()-1]
            if not v:
                raise ValueError("dependent stabilizers")
            basis[v.bit_length()-1]=v
    if t not in TYPE_NAMES:
        raise TypeError("unsupported contract domain")


def body(spec):
    t=type(spec)
    if t is CleanInput:
        return {"ancillas":list(spec.ancillas)}
    if t in (RelativeAction,Equivalent):
        ref={"width":spec.reference.width,"program_digest":spec.reference.program_digest}
        return {"reference":ref,**({"ancillas":list(spec.ancillas)} if t is RelativeAction else {"strict":spec.strict})}
    if t is Separable:
        return {"cut":spec.cut}
    if t is ZBranch:
        return {"wire":spec.wire,"outcome":spec.outcome,"observable":obs_data(spec.observable),
                "probability":[spec.probability.a,spec.probability.b,spec.probability.exponent],
                "expectation":[spec.expectation.a,spec.expectation.b,spec.expectation.exponent]}
    if t is SumTransition:
        return {k:[[obs_data(p),fraction(c)] for p,c in getattr(spec,k)] for k in ("pre","post")}
    if t is NoiseAfter:
        return {"pre":obs_data(spec.pre),"post":obs_data(spec.post),
                "entries":[[obs_data(p),w] for p,w in spec.entries],
                "denominator":spec.denominator,"coefficient":fraction(spec.coefficient,257)}
    if t is Correctable:
        return {k:[obs_data(p) for p in getattr(spec,k)] for k in ("stabilizers","errors")}
    raise TypeError("domain")


FIELDS = {
    "clean-input":{"ancillas"}, "relative-action":{"reference","ancillas"},
    "equivalent":{"reference","strict"}, "separable":{"cut"},
    "z-branch":{"wire","outcome","observable","probability","expectation"},
    "sum-transition":{"pre","post"}, "noise-after":{"pre","post","entries","denominator","coefficient"},
    "correctable":{"stabilizers","errors"},
}


def bounded_list(value,cap):
    if type(value) is not list or len(value)>cap:
        raise ValueError("bounded list")
    return value


def pairs(value,cap):
    return [(p[0],p[1]) for p in bounded_list(value,cap)
            if type(p) is list and len(p)==2] if all(type(p) is list and len(p)==2 for p in bounded_list(value,cap)) else _bad_pair()


def _bad_pair():
    raise ValueError("pair")


def decode(domain,data):
    if type(domain) is not str or domain not in FIELDS or type(data) is not dict or set(data)!=FIELDS[domain]:
        raise ValueError("domain fields")
    d=dict(data)
    if "ancillas" in d:
        d["ancillas"]=tuple(bounded_list(d["ancillas"],64))
    if "reference" in d:
        r=d["reference"]
        if type(r) is not dict or set(r)!={"width","program_digest"}:
            raise ValueError("reference fields")
        d["reference"]=Reference(**r)
    if domain=="z-branch":
        d["observable"]=read_obs(d["observable"])
        for k in ("probability","expectation"):
            v=bounded_list(d[k],3)
            if len(v)!=3:raise ValueError("dyadic fields")
            d[k]=Dyadic(*v)
    if domain=="sum-transition":
        for k in ("pre","post"):
            d[k]=tuple((read_obs(p),read_fraction(c)) for p,c in pairs(d[k],64))
    if domain=="noise-after":
        for k in ("pre","post"):
            d[k]=read_obs(d[k])
        d["entries"]=tuple((read_obs(p),w) for p,w in pairs(d["entries"],16))
        d["coefficient"]=read_fraction(d["coefficient"])
    if domain=="correctable":
        for k in ("stabilizers","errors"):
            d[k]=tuple(read_obs(p) for p in bounded_list(d[k],128))
    return SPEC_TYPES[domain](**d)


@dataclass(frozen=True, slots=True)
class NamedDomain:
    name: str
    specification: CleanInput | RelativeAction | Equivalent | Separable | ZBranch | SumTransition | NoiseAfter | Correctable

    def __post_init__(self):
        check_name(self.name)
        if type(self.specification) not in TYPE_NAMES:
            raise TypeError("domain")

    def validate(self,width):
        validate(self.specification,width)

    def to_data(self):
        return {"name":self.name,"domain":TYPE_NAMES[type(self.specification)],"specification":body(self.specification)}

    @classmethod
    def from_data(cls,data):
        if type(data) is not dict or set(data)!={"name","domain","specification"}:
            raise ValueError("named domain fields")
        return cls(data["name"],decode(data["domain"],data["specification"]))

"""Typed contract data prototype for the ten admitted domains.

This is a bounded serialization model, not a theorem prover or new language.
Legacy tuple masks are produced only at the explicit width-checked boundary.
"""
from dataclasses import dataclass
import hashlib
import json
from .models import Observable, canonical, unique_object, width_check

from .domains import NamedDomain

SCHEMA = "qcontract.contract-plan/v1"
DOMAINS = ("transition", "state-eigen")


def observable_data(o):
    return {"width": o.width, "x": o.x, "z": o.z, "sign": o.sign}


def read_observable(data):
    if type(data) is not dict or set(data) != {"width", "x", "z", "sign"}:
        raise ValueError("observable fields")
    return Observable(**data)


@dataclass(frozen=True, slots=True)
class Claim:
    name: str
    domain: str
    after: Observable
    before: Observable | None = None

    def __post_init__(self):
        if (type(self.name) is not str or not 1 <= len(self.name) <= 96
                or self.name != self.name.strip() or not self.name.isprintable()):
            raise ValueError("claim name")
        if type(self.domain) is not str or self.domain not in DOMAINS:
            raise ValueError("unsupported domain")
        if type(self.after) is not Observable:
            raise TypeError("after observable")
        if self.domain == "transition":
            if type(self.before) is not Observable or self.before.width != self.after.width:
                raise ValueError("transition requires two same-width observables")
        elif self.before is not None:
            raise ValueError("zero-input claim cannot declare a before observable")

    def to_data(self):
        return {"name": self.name, "domain": self.domain,
                "before": None if self.before is None else observable_data(self.before),
                "after": observable_data(self.after)}

    def legacy_masks(self, width):
        return (None if self.before is None else self.before.mask_for(width),
                self.after.mask_for(width))


@dataclass(frozen=True, slots=True)
class ContractIR:
    width: int
    claims: tuple[Claim | NamedDomain, ...]

    def __post_init__(self):
        width_check(self.width)
        if type(self.claims) is not tuple or not 1 <= len(self.claims) <= 64:
            raise ValueError("1–64 claims required")
        names = set()
        for claim in self.claims:
            if type(claim) is Claim:
                claim.legacy_masks(self.width)
            elif type(claim) is NamedDomain:
                claim.validate(self.width)
            else:
                raise TypeError("typed claim required")
            if claim.name in names:
                raise ValueError("duplicate claim name")
            names.add(claim.name)

    @classmethod
    def states(cls, width: int, /, **properties: Observable | str) -> "ContractIR":
        """Named zero-input +1 Pauli eigenconditions, in declaration order."""
        from .authoring_pilot import state_eigen
        return cls(width, tuple(state_eigen(name, observable=value)
                                for name, value in properties.items()))

    @classmethod
    def transitions(cls, width: int, /, **properties: tuple[Observable | str, Observable | str]) -> "ContractIR":
        """Named all-input Pauli transitions, each pair (before, after)."""
        from .authoring_pilot import transition
        claims = []
        for name, pair in properties.items():
            if type(pair) is not tuple or len(pair) != 2:
                raise ValueError("transition requires a (before, after) tuple")
            claims.append(transition(name, before=pair[0], after=pair[1]))
        return cls(width, tuple(claims))

    def to_data(self):
        return {"schema": SCHEMA, "width": self.width,
                "claims": [c.to_data() for c in self.claims]}

    def to_json(self):
        return canonical(self.to_data())

    @property
    def digest(self):
        # Includes order and human names; separate from mathematical obligation ID.
        return hashlib.sha256(self.to_json()).hexdigest()

    @classmethod
    def from_json(cls, raw):
        if type(raw) is not bytes or len(raw) > 12_000_000:
            raise ValueError("bounded contract JSON bytes")
        try:
            data = json.loads(raw, object_pairs_hook=unique_object)
        except (RecursionError, UnicodeError, json.JSONDecodeError) as e:
            raise ValueError("invalid contract JSON") from e
        if type(data) is not dict or set(data) != {"schema", "width", "claims"}:
            raise ValueError("contract fields")
        if data["schema"] != SCHEMA:
            raise ValueError("schema")
        width_check(data["width"])
        rows = data["claims"]
        if type(rows) is not list or not 1 <= len(rows) <= 64:
            raise ValueError("claims")
        claims = []
        for row in rows:
            if type(row) is dict and "specification" in row:
                claims.append(NamedDomain.from_data(row))
                continue
            if type(row) is not dict or set(row) != {"name", "domain", "before", "after"}:
                raise ValueError("claim fields")
            before = None if row["before"] is None else read_observable(row["before"])
            claims.append(Claim(row["name"], row["domain"], read_observable(row["after"]), before))
        return cls(data["width"], tuple(claims))

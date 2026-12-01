"""V0 prototype: immutable circuit and width-safe Pauli data, ordinary Python.

No Qiskit or native dependency. This is an internal candidate, not the
public API. Exact verification remains in the existing qualified engine.
"""
from dataclasses import dataclass
import hashlib
import json

MAX_WIRES = 1024
MAX_GATES = 100_000
GATES = {"h": 1, "s": 1, "sdg": 1, "x": 1, "z": 1, "cx": 2, "t": 1, "tdg": 1}
SCHEMA = "qcontract.program/v1"


def width_check(width):
    if type(width) is not int or not 1 <= width <= MAX_WIRES:
        raise ValueError("width must be an integer from 1 to 1024")


def wire_check(wire, width):
    if type(wire) is not int or not 0 <= wire < width:
        raise ValueError("wire outside program width")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")


def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out


@dataclass(frozen=True, slots=True)
class Operation:
    gate: str
    wires: tuple[int, ...]

    def __post_init__(self):
        if type(self.gate) is not str or self.gate not in GATES:
            raise ValueError("unsupported gate")
        if type(self.wires) is not tuple or len(self.wires) != GATES[self.gate]:
            raise ValueError("gate arity")
        if any(type(w) is not int or not 0 <= w < MAX_WIRES for w in self.wires):
            raise ValueError("wire")
        if len(set(self.wires)) != len(self.wires):
            raise ValueError("aliased wires")


@dataclass(frozen=True, slots=True)
class ProgramIR:
    width: int
    operations: tuple[Operation, ...] = ()

    def __post_init__(self):
        width_check(self.width)
        if type(self.operations) is not tuple or len(self.operations) > MAX_GATES:
            raise ValueError("bounded operation tuple")
        for op in self.operations:
            if type(op) is not Operation:
                raise TypeError("Operation required")
            for w in op.wires:
                wire_check(w, self.width)

    def to_data(self):
        return {"schema": SCHEMA, "width": self.width, "wire_order": "little-endian",
                "operations": [{"gate": o.gate, "wires": list(o.wires)} for o in self.operations]}

    def to_json(self):
        return canonical(self.to_data())

    @property
    def digest(self):
        return hashlib.sha256(self.to_json()).hexdigest()

    @classmethod
    def from_json(cls, raw):
        if type(raw) is not bytes or len(raw) > 8_000_000:
            raise ValueError("bounded JSON bytes")
        try:
            data = json.loads(raw, object_pairs_hook=unique_object)
        except (RecursionError, UnicodeError, json.JSONDecodeError) as e:
            raise ValueError("invalid program JSON") from e
        if type(data) is not dict or set(data) != {"schema", "width", "wire_order", "operations"}:
            raise ValueError("program fields")
        if data["schema"] != SCHEMA or data["wire_order"] != "little-endian":
            raise ValueError("schema or wire order")
        width_check(data["width"])
        ops = data["operations"]
        if type(ops) is not list or len(ops) > MAX_GATES:
            raise ValueError("operations")
        result = []
        for item in ops:
            if type(item) is not dict or set(item) != {"gate", "wires"} or type(item["wires"]) is not list:
                raise ValueError("operation fields")
            result.append(Operation(item["gate"], tuple(item["wires"])))
        return cls(data["width"], tuple(result))

    def then(self, other):
        if type(other) is not ProgramIR or self.width != other.width:
            raise ValueError("composition width")
        if len(self.operations)+len(other.operations) > MAX_GATES:
            raise ValueError("operation cap")
        return ProgramIR(self.width, self.operations+other.operations)

    def adjoint(self):
        inverse = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
        return ProgramIR(self.width, tuple(Operation(inverse.get(o.gate, o.gate), o.wires)
                                           for o in reversed(self.operations)))


@dataclass(frozen=True, slots=True)
class Observable:
    width: int
    x: int
    z: int
    sign: int = 0

    def __post_init__(self):
        width_check(self.width)
        if any(type(v) is not int or not 0 <= v < (1 << self.width) for v in (self.x, self.z)):
            raise ValueError("observable mask")
        if type(self.sign) is not int or self.sign not in (0, 1):
            raise ValueError("observable sign")

    @classmethod
    def from_label(cls, label):
        if type(label) is not str:
            raise TypeError("label")
        negative = label.startswith("-")
        axes = label[1:] if negative else label
        width_check(len(axes))
        x = z = 0
        for wire, axis in enumerate(reversed(axes)):
            if axis not in "IXYZ":
                raise ValueError("Pauli axis")
            if axis in "XY":
                x |= 1 << wire
            if axis in "YZ":
                z |= 1 << wire
        return cls(len(axes), x, z, int(negative))

    def mask_for(self, width):
        width_check(width)
        if width != self.width:
            raise ValueError("declared observable width differs from program")
        return self.x, self.z, self.sign

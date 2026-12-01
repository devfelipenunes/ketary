"""Experimental ordinary-Python authoring and logical resource accounting.

No new language; no public API commitment. Builder mutation is explicit:
snapshot returns independent immutable ProgramIR. No execution or proof.
"""
from dataclasses import dataclass
from .models import MAX_GATES, Operation, ProgramIR, Observable, width_check, wire_check
from .contracts import Claim, ContractIR


class Circuit:
    def __init__(self,width:int):
        width_check(width)
        self._width=width
        self._operations=[]

    @property
    def width(self)->int:
        return self._width

    def append(self,gate:str,*wires:int)->"Circuit":
        op=Operation(gate,wires)
        for w in wires:
            wire_check(w,self.width)
        if len(self._operations)>=MAX_GATES:
            raise ValueError("gate cap")
        self._operations.append(op)
        return self

    def h(self,w:int)->"Circuit": return self.append("h",w)
    def s(self,w:int)->"Circuit": return self.append("s",w)
    def sdg(self,w:int)->"Circuit": return self.append("sdg",w)
    def x(self,w:int)->"Circuit": return self.append("x",w)
    def z(self,w:int)->"Circuit": return self.append("z",w)
    def t(self,w:int)->"Circuit": return self.append("t",w)
    def tdg(self,w:int)->"Circuit": return self.append("tdg",w)
    def cx(self,control:int,target:int)->"Circuit": return self.append("cx",control,target)

    def snapshot(self)->ProgramIR:
        return ProgramIR(self.width,tuple(self._operations))

    @classmethod
    def from_program(cls, program:ProgramIR)->"Circuit":
        """Start an independent mutable builder from an immutable program."""
        if type(program) is not ProgramIR:
            raise TypeError("ProgramIR required")
        return cls(program.width).extend(program)

    def extend(self,program:ProgramIR,*,wires:tuple[int,...]|None=None)->"Circuit":
        """Append a same-width program in identity order, or map wires explicitly."""
        if type(program) is not ProgramIR:
            raise ValueError("explicit wire mapping")
        if wires is None:
            if program.width != self.width:
                raise ValueError("explicit wire mapping required for different widths")
            wires = tuple(range(self.width))
        if type(wires) is not tuple or len(wires)!=program.width:
            raise ValueError("explicit wire mapping")
        for w in wires:
            wire_check(w,self.width)
        if len(set(wires))!=len(wires):
            raise ValueError("mapping aliases")
        if len(self._operations)+len(program.operations)>MAX_GATES:
            raise ValueError("gate cap")
        # Validate complete staged operation list before mutating.
        staged=[Operation(o.gate,tuple(wires[w] for w in o.wires)) for o in program.operations]
        self._operations.extend(staged)
        return self


def _observable(value:Observable|str)->Observable:
    return Observable.from_label(value) if type(value) is str else value

def transition(name:str,*,before:Observable|str,after:Observable|str)->Claim:
    """All-input signed Pauli transition; labels use rightmost wire zero."""
    return Claim(name,"transition",_observable(after),_observable(before))

def state_eigen(name:str,*,observable:Observable|str)->Claim:
    """Zero-input +1 eigencondition; labels use rightmost wire zero."""
    return Claim(name,"state-eigen",_observable(observable))


@dataclass(frozen=True,slots=True)
class LogicalResources:
    width:int
    gates:int
    t_count:int
    two_qubit_gates:int
    depth:int


def resources(program:ProgramIR)->LogicalResources:
    """ASAP logical depth on per-wire dependency graph; not hardware cost."""
    if type(program) is not ProgramIR:
        raise TypeError("ProgramIR")
    levels=[0]*program.width
    t=two=0
    for op in program.operations:
        level=1+max(levels[w] for w in op.wires)
        for w in op.wires:
            levels[w]=level
        t+=op.gate in ("t","tdg")
        two+=len(op.wires)==2
    return LogicalResources(program.width,len(program.operations),t,two,max(levels))


@dataclass(frozen=True,slots=True)
class ResourceLimits:
    max_width:int|None=None
    max_gates:int|None=None
    max_t_count:int|None=None
    max_two_qubit_gates:int|None=None
    max_depth:int|None=None

    def __post_init__(self):
        for v in (self.max_width,self.max_gates,self.max_t_count,self.max_two_qubit_gates,self.max_depth):
            if v is not None and (type(v) is not int or v<0):
                raise ValueError("nonnegative integer resource limit")

    def violations(self,program:ProgramIR)->tuple[str,...]:
        r=resources(program)
        pairs=(("width",r.width,self.max_width),("gates",r.gates,self.max_gates),
               ("t_count",r.t_count,self.max_t_count),("two_qubit_gates",r.two_qubit_gates,self.max_two_qubit_gates),
               ("depth",r.depth,self.max_depth))
        return tuple(name for name,actual,limit in pairs if limit is not None and actual>limit)

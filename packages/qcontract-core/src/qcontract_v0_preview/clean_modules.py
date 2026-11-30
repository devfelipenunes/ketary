"""Static Clifford modules and clean-ancilla preservation for arbitrary data.

For each clean output wire j, U† Z_j U must belong to the positive
Z-only stabilizer group of the input clean wires. This characterizes
preservation of the whole clean subspace for Clifford U, not merely
one prepared input. No dirty-ancilla or general non-Clifford claim.
"""
from dataclasses import dataclass
from .models import ProgramIR,Operation,Observable,MAX_GATES,width_check,wire_check
from .wide_clifford import image
from .portable_clifford import independent_step

@dataclass(frozen=True,slots=True)
class Module:
    program:ProgramIR
    clean:tuple[int,...]
    def __post_init__(self):
        if type(self.program) is not ProgramIR or type(self.clean) is not tuple:
            raise TypeError("typed module")
        if not 1<=len(self.clean)<=64:
            raise ValueError("clean wire count")
        for w in self.clean:wire_check(w,self.program.width)
        if tuple(sorted(set(self.clean)))!=self.clean:
            raise ValueError("sorted unique clean wires")

    def embed(self,width,wires):
        width_check(width)
        if type(wires) is not tuple or len(wires)!=self.program.width:
            raise ValueError("explicit wire map")
        for w in wires:wire_check(w,width)
        if len(set(wires))!=len(wires):raise ValueError("aliased wires")
        return Module(ProgramIR(width,tuple(Operation(op.gate,tuple(wires[i] for i in op.wires))
                          for op in self.program.operations)),tuple(sorted(wires[i] for i in self.clean)))

    def repeat(self,count):
        if type(count) is not int or not 1<=count<=100_000:
            raise ValueError("repeat count")
        if count*len(self.program.operations)>MAX_GATES:raise ValueError("gate cap")
        return Module(ProgramIR(self.program.width,self.program.operations*count),self.clean)

@dataclass(frozen=True,slots=True)
class CleanReport:
    status:str
    program_digest:str
    clean:tuple[int,...]
    images:tuple[Observable,...]
    work:int

def classify(images,clean):
    mask=sum(1<<w for w in clean)
    return "PASS" if all(o.x==0 and o.sign==0 and o.z&~mask==0 for o in images) else "FAIL"

def verify_clean(module,*,max_work=2_000_000):
    if type(module) is not Module:raise TypeError("Module")
    if type(max_work) is not int or not 1<=max_work<=2_000_000:
        raise ValueError("logical work cap")
    p=module.program;digest=p.digest
    if any(op.gate in ("t","tdg") for op in p.operations):
        return CleanReport("UNSUPPORTED",digest,module.clean,(),0)
    cost=len(p.operations)*len(module.clean)
    if cost>max_work:return CleanReport("INCONCLUSIVE",digest,module.clean,(),0)
    values=tuple(image(p,Observable(p.width,0,1<<w),max_work=max(1,len(p.operations))).image
                 for w in module.clean)
    return CleanReport(classify(values,module.clean),digest,module.clean,values,cost)

def replay_clean(module,report,*,max_work=2_000_000):
    """Recompute via generator multiplication, not the producer's gate step."""
    if type(module) is not Module or type(report) is not CleanReport:
        raise TypeError("typed module and report")
    if type(max_work) is not int or not 1<=max_work<=2_000_000:raise ValueError("logical work cap")
    p=module.program
    if report.program_digest!=p.digest or report.clean!=module.clean:return "invalid"
    if any(op.gate in ("t","tdg") for op in p.operations):return "unavailable"
    if report.status not in ("PASS","FAIL"):return "unavailable"
    cost=len(p.operations)*len(module.clean)
    if cost>max_work:return "exhausted"
    if type(report.work) is not int or report.work!=cost or type(report.images) is not tuple:
        return "invalid"
    values=[]
    for w in module.clean:
        o=Observable(p.width,0,1<<w)
        for op in reversed(p.operations):o=independent_step(o,op)
        values.append(o)
    return "valid" if tuple(values)==report.images and classify(values,module.clean)==report.status else "invalid"

"""Explicit, deterministic experimental routing; no hidden fallback."""
from dataclasses import dataclass
from .models import ProgramIR
from .contracts import Claim,ContractIR
from .wide_clifford import _image_admitted
from .bridge import verify_program

@dataclass(frozen=True,slots=True)
class Route:
    engine:str
    reason:str

@dataclass(frozen=True,slots=True)
class Verdict:
    name:str
    status:str
    route:str
    program_digest:str
    quota:int
    logical_work:int|None
    detail:object=None

def select(program,plan,*,engine="auto"):
    if type(program) is not ProgramIR or type(plan) is not ContractIR or program.width!=plan.width:
        raise ValueError("typed matching program and plan")
    if engine not in ("auto","wide-clifford","native"):
        raise ValueError("unknown engine")
    wide=all(type(c) is Claim and c.domain in ("transition","state-eigen") for c in plan.claims) and all(o.gate not in ("t","tdg") for o in program.operations)
    if engine=="wide-clifford" or (engine=="auto" and wide):
        return Route("wide-clifford","all claims and operations admitted") if wide else Route("unsupported","wide profile requires Clifford Transition/StateEigen")
    if program.width<=64:
        return Route("native","native width admitted; domain qualification delegated")
    return Route("unsupported","native width exceeds 64 and wide profile unavailable")

def verify(program,plan,*,max_work=2_000_000,engine="auto",references=None):
    if type(max_work) is not int or not 1<=max_work<=2_000_000:
        raise ValueError("logical work cap")
    route=select(program,plan,engine=engine)
    quota=max_work//len(plan.claims)
    digest=program.digest
    if route.engine=="unsupported":
        return tuple(Verdict(c.name,"UNSUPPORTED",route.engine,digest,quota,0,route.reason) for c in plan.claims)
    if route.engine=="native":
        out=verify_program(program,plan,max_work=max_work,references=references)
        return tuple(Verdict(name,r.status,"native",digest,quota,None,r) for name,r in out.results)
    results=[]
    for c in plan.claims:
        if quota==0:
            results.append(Verdict(c.name,"INCONCLUSIVE",route.engine,digest,0,0))
            continue
        # select() and the immutable ContractIR have already admitted every
        # gate and observable. Share the one canonical program identity.
        r=_image_admitted(program,c.after,quota,False,digest)
        if r.status=="PASS":
            from .wide_clifford import Report
            ok=(r.image==c.before if c.domain=="transition" else r.image.x==0 and r.image.sign==0)
            r=Report("PASS" if ok else "FAIL",r.program_digest,r.image,r.work,r.trace)
        results.append(Verdict(c.name,r.status,route.engine,digest,quota,r.work,r))
    return tuple(results)

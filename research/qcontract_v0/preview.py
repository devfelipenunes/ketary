"""Bounded core-only SDK preview; deliberately separate from current Alpha."""
from .models import ProgramIR, Observable
from .contracts import ContractIR
from .authoring_pilot import Circuit, transition, state_eigen, resources, ResourceLimits
from .engine_selection import verify as _verify, select as _select
from .checked_rewrite import compile_cancel,replay
from .sparse_backend import run_sparse
from .reference_backend import run
from dataclasses import dataclass

def verify(program,plan,*,max_work=2_000_000,engine="wide-clifford",references=None):
    # The default remains core-only; explicit native/auto admission is optional.
    import importlib.util
    if _select(program,plan,engine=engine).engine=="native" and importlib.util.find_spec("qcontract") is None:
        raise RuntimeError("native profile requires the qualified local Alpha and native wheels")
    return _verify(program,plan,max_work=max_work,engine=engine,references=references)

@dataclass(frozen=True,slots=True)
class Artifact:
    source:ProgramIR
    program:ProgramIR
    contract_digest:str
    evidence:object

def require(results):
    if not results or any(r.status!="PASS" for r in results):
        raise ValueError("contract not established")

def compile_checked(program,plan,*,max_work=2_000_000):
    require(verify(program,plan,max_work=max_work))
    target,evidence=compile_cancel(program)
    if replay(program,target,evidence)!="valid":
        raise ValueError("rewrite not established")
    require(verify(target,plan,max_work=max_work))
    return Artifact(program,target,plan.digest,evidence)

def run_checked(artifact,plan,*,backend="sparse",max_work=2_000_000):
    if type(artifact) is not Artifact or type(plan) is not ContractIR:
        raise TypeError("typed artifact and plan required")
    if artifact.contract_digest!=plan.digest:
        raise ValueError("contract identity mismatch")
    if replay(artifact.source,artifact.program,artifact.evidence)!="valid":
        raise ValueError("rewrite not established")
    require(verify(artifact.program,plan,max_work=max_work))
    if backend=="sparse":return run_sparse(artifact.program)
    if backend=="dense":return run(artifact.program)
    raise ValueError("unsupported backend")

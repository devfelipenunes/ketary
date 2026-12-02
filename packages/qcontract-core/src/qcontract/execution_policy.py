"""Explicit numeric execution budgets; separate from verification work.

Bounds logical amplitude updates and allocated support, not wall time,
physical memory, or hardware fidelity. No hidden backend fallback.
"""
from dataclasses import dataclass
from .models import ProgramIR
from . import reference_backend as dense
from . import sparse_backend as sparse

@dataclass(frozen=True,slots=True)
class ExecutionPolicy:
    backend:str="sparse"
    max_work:int=4_000_000
    max_support:int=65_536
    def __post_init__(self):
        if self.backend not in ("dense","sparse","dense-vector"):
            raise ValueError("execution backend")
        sparse.bounded(self.max_work,sparse.MAX_WORK,"execution work")
        sparse.bounded(self.max_support,sparse.MAX_SUPPORT,"execution support")

@dataclass(frozen=True,slots=True)
class ExecutionUsage:
    backend:str
    work:int
    peak_support:int
    work_unit:str
    support_unit:str
    work_limit:int
    support_limit:int

def execute(program,policy=ExecutionPolicy()):
    if type(program) is not ProgramIR or type(policy) is not ExecutionPolicy:
        raise TypeError("typed program and execution policy")
    if policy.backend in ("dense","dense-vector"):
        if program.width>dense.MAX_WIDTH:
            raise sparse.ResourceLimit("dense width cap")
        size=1<<program.width
        cost=len(program.operations)*size
        if size>policy.max_support or cost>policy.max_work:
            raise sparse.ResourceLimit("dense execution budget")
        result=dense.run_vectorized(program) if policy.backend=="dense-vector" else dense.run(program)
        usage=ExecutionUsage(policy.backend,cost,size,"reserved-amplitude-visits",
                             "allocated-state-slots",policy.max_work,policy.max_support)
    else:
        result=sparse.run_sparse(program,max_work=policy.max_work,max_support=policy.max_support)
        usage=ExecutionUsage("sparse",result.work,result.peak_support,"charged-amplitude-visits",
                             "peak-live-support",policy.max_work,policy.max_support)
    return result,usage

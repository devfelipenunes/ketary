"""Bounded core-only SDK preview; deliberately separate from current Alpha."""
from .models import ProgramIR, Observable
from .contracts import ContractIR
from .authoring_pilot import Circuit, transition, state_eigen, resources, ResourceLimits
from .engine_selection import verify as _verify, select as _select
from .checked_rewrite import compile_cancel,replay
from .sparse_backend import run_sparse
from .reference_backend import run
from dataclasses import dataclass
from .execution_policy import ExecutionPolicy,execute

def verify(program,plan,*,max_work=2_000_000,engine="wide-clifford",references=None):
    # The default remains core-only; explicit native/auto admission is optional.
    import importlib.util
    if _select(program,plan,engine=engine).engine=="native" and importlib.util.find_spec("_qcontract_native_api") is None:
        raise RuntimeError("native profile requires the qualified local Alpha and native wheels")
    return _verify(program,plan,max_work=max_work,engine=engine,references=references)

@dataclass(frozen=True,slots=True)
class Artifact:
    source:ProgramIR
    program:ProgramIR
    contract_digest:str
    evidence:object

def require(results, *, stage="verification"):
    # Preserve fail-closed acceptance; expose the existing bounded verdict data.
    if not results:
        raise ValueError(f"contract not established ({stage}): no obligations")
    unresolved = tuple(r for r in results if r.status != "PASS")
    if unresolved:
        failures = "; ".join(
            f"{r.name!r}={r.status} [route={r.route}, quota={r.quota}]"
            for r in unresolved
        )
        raise ValueError(f"contract not established ({stage}): {failures}")

def compile_checked(program,plan,*,max_work=2_000_000):
    require(verify(program,plan,max_work=max_work), stage="source verification")
    target,evidence=compile_cancel(program)
    if replay(program,target,evidence)!="valid":
        raise ValueError("rewrite not established")
    require(verify(target,plan,max_work=max_work), stage="target verification")
    return Artifact(program,target,plan.digest,evidence)

def run_checked(artifact,plan,*,backend="sparse",max_work=2_000_000,execution_policy=None,report_usage=False):
    if type(report_usage) is not bool:raise ValueError("report_usage flag")
    policy=ExecutionPolicy(backend=backend) if execution_policy is None else execution_policy
    if type(policy) is not ExecutionPolicy or policy.backend!=backend:
        raise ValueError("execution policy/backend mismatch")
    if type(artifact) is not Artifact or type(plan) is not ContractIR:
        raise TypeError("typed artifact and plan required")
    if artifact.contract_digest!=plan.digest:
        raise ValueError("contract identity mismatch")
    if replay(artifact.source,artifact.program,artifact.evidence)!="valid":
        raise ValueError("rewrite not established")
    require(verify(artifact.program,plan,max_work=max_work), stage="execution verification")
    result,usage=execute(artifact.program,policy)
    return (result,usage) if report_usage else result

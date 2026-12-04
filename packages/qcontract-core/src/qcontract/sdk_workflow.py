"""Bound Contract-First lifecycle and explicit independent portable replay.

A replay result describes supplied immutable inputs. It is not an execution
authorization token, a signature, or a proof about hardware.
"""
from dataclasses import dataclass
import json
from .models import ProgramIR,canonical,unique_object
from .contracts import ContractIR
from .sdk_admission import admit_references
from .sdk_session import SDKSession,SDKReport
from .compact_evidence import SCHEMA as COMPACT_SCHEMA,check_compact,MAX_BYTES,_check_canonical_compact
from .specialized_evidence import SCHEMA as SPECIALIZED_SCHEMA,check_specialized
from .execution_policy import ExecutionPolicy
from .portable_report import inputs

@dataclass(frozen=True,slots=True)
class SDKPolicy:
    max_work:int=2_000_000
    portable:bool=True
    interval:int=0
    def __post_init__(self):
        if type(self.max_work) is not int or not 1<=self.max_work<=2_000_000:raise ValueError("verification budget")
        if type(self.portable) is not bool:raise TypeError("portable policy")
        if type(self.interval) is not int or not (self.interval==0 or 256<=self.interval<=4096) or self.interval and not self.portable:raise ValueError("checkpoint policy")

@dataclass(frozen=True,slots=True)
class PortableReplay:
    status:str
    verdicts:tuple[str,...]=()
    @property
    def established(self):
        return self.status=="valid" and bool(self.verdicts) and all(v=="PASS" for v in self.verdicts)

def replay_evidence(program,plan,raw,*,references=None,max_work=2_000_000):
    """Dispatch by a bounded canonical schema, never by a caller verdict."""
    if type(max_work) is not int or not 1<=max_work<=2_000_000:raise ValueError("verification budget")
    inputs(program,plan,max_work)
    invalid=PortableReplay("invalid")
    if type(raw) is not bytes or len(raw)>MAX_BYTES:return invalid
    refs=dict(admit_references(program,plan,references).references)
    try:
        payload=json.loads(raw,object_pairs_hook=unique_object)
        if type(payload) is not dict or canonical(payload)!=raw:return invalid
        schema=payload.get("schema")
        if schema==COMPACT_SCHEMA:
            if refs:return invalid
            c=_check_canonical_compact(program,plan,payload,max_work=max_work)
        elif schema==SPECIALIZED_SCHEMA:
            c=check_specialized(program,plan,raw,references=refs,max_work=max_work)
        else:return invalid
        return PortableReplay(c.status,c.verdicts)
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):return invalid

@dataclass(frozen=True,slots=True)
class BoundContract:
    intent:ContractIR
    policy:SDKPolicy=SDKPolicy()
    references:tuple[tuple[str,ProgramIR],...]=()
    def __post_init__(self):
        if type(self.intent) is not ContractIR or type(self.policy) is not SDKPolicy:raise TypeError("typed intent and policy")
        if type(self.references) is not tuple or len(self.references)>64:raise ValueError("frozen reference tuple")
        if any(type(p) is not tuple or len(p)!=2 or type(p[0]) is not str or type(p[1]) is not ProgramIR for p in self.references):raise ValueError("reference entry")
        refs=dict(self.references)
        if len(refs)!=len(self.references):raise ValueError("duplicate reference")
        a=admit_references(ProgramIR(self.intent.width),self.intent,refs)
        if a.references!=self.references:raise ValueError("canonical reference order")
    def verify(self,program):
        return SDKSession().verify(program,self.intent,max_work=self.policy.max_work,portable=self.policy.portable,interval=self.policy.interval,references=dict(self.references))
    def explain(self,program):
        report=self.verify(program)
        reasons={"PASS":"property established in the admitted ideal model","FAIL":"property refuted","INCONCLUSIVE":"no decision within the logical budget","UNSUPPORTED":"outside the admitted route"}
        return tuple({"name":r.name,"route":r.route,"verdict":r.verdict,"reason":reasons[r.verdict],"work":r.work,"quota":r.quota,"portable_complete":report.portable_complete} for r in report.rows)
    def replay(self,program,raw):
        return replay_evidence(program,self.intent,raw,references=dict(self.references),max_work=self.policy.max_work)
    def run(self,program,*,execution_policy):
        # No SDKReport or evidence argument: always verify the actual program.
        return SDKSession().execute_verified(program,self.intent,execution_policy=execution_policy,portable=self.policy.portable,interval=self.policy.interval,max_work=self.policy.max_work,references=dict(self.references))

def bind(intent,*,policy=SDKPolicy(),references=None):
    if type(intent) is not ContractIR or type(policy) is not SDKPolicy:raise TypeError("typed intent and policy")
    a=admit_references(ProgramIR(intent.width),intent,references)
    return BoundContract(intent,policy,a.references)

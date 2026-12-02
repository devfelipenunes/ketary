"""Explicit experimental SDK lifecycle; no implicit native fallback."""
from dataclasses import dataclass
from .models import ProgramIR
from .contracts import ContractIR,Claim
from .domains import NamedDomain,Equivalent
from .wide_clifford import _image_admitted,_batch_images_admitted,_prefer_batch
from .compact_evidence import produce_compact,check_compact
from .structured_t import structured_transition,replay_structured
from .residual_equivalence import residual_equivalence,replay_residual
from .execution_policy import ExecutionPolicy,execute
from .sdk_admission import admit_references
from .specialized_evidence import produce_specialized,check_specialized

@dataclass(frozen=True,slots=True)
class SDKRow:
    name:str
    route:str
    verdict:str
    quota:int
    work:int

@dataclass(frozen=True,slots=True)
class SDKReport:
    program_digest:str
    contract_digest:str
    rows:tuple[SDKRow,...]
    evidence:bytes|None=None
    evidence_status:str="unavailable"
    @property
    def accepted(self):return bool(self.rows) and all(r.verdict=="PASS" for r in self.rows)
    @property
    def portable_complete(self):return self.evidence is not None and self.evidence_status=="valid"
    def require(self,*,portable=False):
        if type(portable) is not bool:raise TypeError("portable policy")
        if not self.accepted:raise ValueError("contract not established: "+", ".join(r.name+"="+r.verdict for r in self.rows if r.verdict!="PASS"))
        if portable and not self.portable_complete:raise ValueError("complete portable evidence unavailable")
        return self

class SDKSession:
    """All work budgets apply separately to producer and independent replay.
    No persistent authorization, automatic native fallback, or hardware proof.
    """
    def verify(self,program,plan,*,max_work=2_000_000,portable=False,interval=0,references=None):
        if type(program) is not ProgramIR or type(plan) is not ContractIR or program.width!=plan.width:raise ValueError("matching typed inputs")
        if type(max_work) is not int or not 1<=max_work<=2_000_000:raise ValueError("budget")
        if type(portable) is not bool:raise TypeError("portable policy")
        if type(interval) is not int or not (interval==0 or 256<=interval<=4096) or interval and not portable:raise ValueError("checkpoint policy")
        references=dict(admit_references(program,plan,references).references)
        q=max_work//len(plan.claims);clifford=all(o.gate not in ("t","tdg") for o in program.operations)
        raw=None;status="unavailable";rows=[]
        if portable and clifford and all(type(c) is Claim for c in plan.claims) and q:
            raw=produce_compact(program,plan,max_work=q*len(plan.claims),interval=interval)
            if raw is not None:
                checked=check_compact(program,plan,raw,max_work=q*len(plan.claims))
                if checked.status!="valid":raise RuntimeError("compact replay mismatch")
                rows=[SDKRow(c.name,"compact-clifford",v,q,max(1,len(program.operations))) for c,v in zip(plan.claims,checked.verdicts,strict=True)]
                return SDKReport(program.digest,plan.digest,tuple(rows),raw,"valid")
        if portable and not (clifford and all(type(c) is Claim for c in plan.claims)):
            if interval:raise ValueError("checkpoints available only for all-Clifford claim plans")
            raw=produce_specialized(program,plan,references=references,max_work=max_work)
            if raw is None:raise RuntimeError("specialized evidence byte cap")
            checked=check_specialized(program,plan,raw,references=references,max_work=max_work)
            if checked.status not in ("valid","partial"):raise RuntimeError("specialized replay mismatch")
            rows=tuple(SDKRow(c.name,route,v,q,w) for c,route,v,w in zip(plan.claims,checked.routes,checked.verdicts,checked.work,strict=True))
            return SDKReport(program.digest,plan.digest,rows,raw,checked.status)
        # Immutable program already structurally admitted and classified once.
        digest=program.digest
        batch={}
        claims=[c for c in plan.claims if type(c) is Claim]
        if clifford and q>=max(1,len(program.operations)) and _prefer_batch(program,len(claims)):
            batch=dict(zip((c.name for c in claims),_batch_images_admitted(program,tuple(c.after for c in claims)),strict=True))
        for c in plan.claims:
            if q==0:rows.append(SDKRow(c.name,"blocked","INCONCLUSIVE",q,0));continue
            if type(c) is Claim and clifford:
                if max(1,len(program.operations))>q:
                    rows.append(SDKRow(c.name,"wide-clifford","INCONCLUSIVE",q,0));continue
                image=batch.get(c.name)
                if image is None:image=_image_admitted(program,c.after,q,False,digest).image
                v="PASS" if (image==c.before if c.domain=="transition" else not image.x and not image.sign) else "FAIL"
                rows.append(SDKRow(c.name,"wide-clifford",v,q,max(1,len(program.operations))))
            elif type(c) is Claim and c.domain=="transition":
                r=structured_transition(program,c,max_work=q)
                checked=replay_structured(program,c,max_work=q)
                if r.status!=checked.status or r.work!=checked.work:raise RuntimeError("structured replay mismatch")
                rows.append(SDKRow(c.name,"structured-t",r.status,q,r.work))
            elif type(c) is NamedDomain and type(c.specification) is Equivalent:
                spec=c.specification;ref=references.get(spec.reference.program_digest)
                if type(ref) is not ProgramIR or ref.width!=plan.width :
                    raise ValueError("missing or mismatched reference")
                r=residual_equivalence(program,ref,strict=spec.strict,max_work=q)
                checked=replay_residual(program,ref,strict=spec.strict,max_work=q)
                if r!=checked:raise RuntimeError("residual replay mismatch")
                rows.append(SDKRow(c.name,"residual-"+r.route,r.status,q,r.work))
            else:rows.append(SDKRow(c.name,"unsupported","UNSUPPORTED",q,0))
        return SDKReport(digest,plan.digest,tuple(rows),raw,status)
    def execute_verified(self,program,plan,*,execution_policy,portable=True,max_work=2_000_000,references=None,interval=0):
        if type(execution_policy) is not ExecutionPolicy:raise TypeError("execution policy")
        report=self.verify(program,plan,portable=portable,max_work=max_work,references=references,interval=interval).require(portable=portable)
        result,usage=execute(program,execution_policy)
        if result.program_digest!=report.program_digest:raise RuntimeError("execution identity")
        return report,result,usage

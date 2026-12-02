"""Portable exact mixed-profile reports, independently recomputed, not signed proofs.

The source program, contract and referenced programs are required to replay.
An unresolved row never establishes the contract. Logical per-claim quotas
apply to each pass, not total elapsed time. No native fallback.
"""
from dataclasses import dataclass
import json
from .models import ProgramIR,canonical,unique_object,Observable
from .contracts import ContractIR,Claim
from .domains import NamedDomain,Equivalent
from .portable_report import inputs
from .wide_clifford import image
from .portable_clifford import independent_step
from .structured_t import structured_transition,replay_structured
from .residual_equivalence import residual_equivalence,replay_residual

SCHEMA="qcontract.specialized-report/v1"
MAX_BYTES=1_000_000

@dataclass(frozen=True,slots=True)
class SpecializedCheck:
    status:str
    verdicts:tuple[str,...]=()
    routes:tuple[str,...]=()

def _refs(program,plan,references):
    if references is None:references={}
    if type(references) is not dict or len(references)>64:raise ValueError("bounded references")
    keys={c.specification.reference.program_digest for c in plan.claims if type(c) is NamedDomain and type(c.specification) is Equivalent}
    refs=dict(references)
    if set(refs)!=keys:raise ValueError("missing or unexpected reference")
    if any(type(r) is not ProgramIR or r.width!=program.width for r in refs.values()):raise ValueError("reference type or width")
    if sum(len(r.operations) for r in refs.values())>100_000:raise ValueError("reference operation cap")
    if any(r.digest!=k for k,r in refs.items()):raise ValueError("reference identity")
    return refs

def _identity(program,plan,refs):
    return {"schema":SCHEMA,"program":program.digest,"contract":plan.digest,"references":sorted(refs)}

def _row(program,claim,refs,quota,clifford,*,checking):
    if quota==0:return "blocked","INCONCLUSIVE"
    if type(claim) is Claim:
        if clifford:
            if max(1,len(program.operations))>quota:return "wide-clifford","INCONCLUSIVE"
            if checking:
                cur=claim.after
                for op in reversed(program.operations):cur=independent_step(cur,op)
            else:cur=image(program,claim.after,max_work=quota).image
            v="PASS" if (cur==claim.before if claim.domain=="transition" else not cur.x and not cur.sign) else "FAIL"
            return "wide-clifford",v
        if claim.domain=="transition":
            fn=replay_structured if checking else structured_transition
            return "structured-t",fn(program,claim,max_work=quota).status
    elif type(claim) is NamedDomain and type(claim.specification) is Equivalent:
        spec=claim.specification;fn=replay_residual if checking else residual_equivalence
        r=fn(program,refs[spec.reference.program_digest],strict=spec.strict,max_work=quota)
        return "residual-"+r.route,r.status
    return "unsupported","UNSUPPORTED"

def produce_specialized(program,plan,*,references=None,max_work=2_000_000):
    inputs(program,plan,max_work);refs=_refs(program,plan,references)
    q=max_work//len(plan.claims)
    clifford=all(o.gate not in ("t","tdg") for o in program.operations)
    rows=[]
    for claim in plan.claims:
        route,v=_row(program,claim,refs,q,clifford,checking=False)
        rows.append({"name":claim.name,"route":route,"verdict":v})
    raw=canonical({**_identity(program,plan,refs),"max_work":max_work,"rows":rows})
    return raw if len(raw)<=MAX_BYTES else None

def check_specialized(program,plan,raw,*,references=None,max_work=2_000_000):
    inputs(program,plan,max_work);refs=_refs(program,plan,references)
    invalid=SpecializedCheck("invalid")
    if type(raw) is not bytes or len(raw)>MAX_BYTES:return invalid
    try:
        obj=json.loads(raw,object_pairs_hook=unique_object);ident=_identity(program,plan,refs)
        if type(obj) is not dict or set(obj)!=set(ident)|{"max_work","rows"} or canonical(obj)!=raw:return invalid
        if canonical({k:obj[k] for k in ident})!=canonical(ident):return invalid
        declared=obj["max_work"];inputs(program,plan,declared)
        if declared>max_work:return SpecializedCheck("exhausted")
        rows=obj["rows"]
        if type(rows) is not list or len(rows)!=len(plan.claims):return invalid
        for c,row in zip(plan.claims,rows,strict=True):
            if type(row) is not dict or set(row)!={"name","route","verdict"} or row["name"]!=c.name or type(row["route"]) is not str or row["verdict"] not in ("PASS","FAIL","INCONCLUSIVE","UNSUPPORTED"):return invalid
        q=declared//len(rows);clifford=all(o.gate not in ("t","tdg") for o in program.operations);verdicts=[];routes=[]
        for c,row in zip(plan.claims,rows,strict=True):
            route,v=_row(program,c,refs,q,clifford,checking=True)
            if (route,v)!=(row["route"],row["verdict"]):return invalid
            routes.append(route);verdicts.append(v)
        return SpecializedCheck("valid" if all(v in ("PASS","FAIL") for v in verdicts) else "partial",tuple(verdicts),tuple(routes))
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):return invalid

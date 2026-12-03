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
from .sdk_admission import admit_references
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
    work:tuple[int,...]=()

def _refs(program,plan,references):
    return dict(admit_references(program,plan,references).references)

def _identity(program,plan,refs):
    return {"schema":SCHEMA,"program":program.digest,"contract":plan.digest,"references":sorted(refs)}

def _row(program,claim,refs,quota,clifford,*,checking):
    if quota==0:return "blocked","INCONCLUSIVE",0
    if type(claim) is Claim:
        if clifford:
            if max(1,len(program.operations))>quota:return "wide-clifford","INCONCLUSIVE",0
            if checking:
                cur=claim.after
                for op in reversed(program.operations):cur=independent_step(cur,op)
            else:cur=image(program,claim.after,max_work=quota).image
            v="PASS" if (cur==claim.before if claim.domain=="transition" else not cur.x and not cur.sign) else "FAIL"
            return "wide-clifford",v,max(1,len(program.operations))
        if claim.domain=="transition":
            fn=replay_structured if checking else structured_transition
            r=fn(program,claim,max_work=quota)
            return "structured-t",r.status,r.work
    elif type(claim) is NamedDomain and type(claim.specification) is Equivalent:
        spec=claim.specification;fn=replay_residual if checking else residual_equivalence
        r=fn(program,refs[spec.reference.program_digest],strict=spec.strict,max_work=quota)
        return "residual-"+r.route,r.status,r.work
    return "unsupported","UNSUPPORTED",0

def produce_specialized(program,plan,*,references=None,max_work=2_000_000):
    inputs(program,plan,max_work);refs=_refs(program,plan,references)
    q=max_work//len(plan.claims)
    clifford=all(o.gate not in ("t","tdg") for o in program.operations)
    rows=[]
    for claim in plan.claims:
        route,v,work=_row(program,claim,refs,q,clifford,checking=False)
        rows.append({"name":claim.name,"route":route,"verdict":v,"work":work})
    raw=canonical({**_identity(program,plan,refs),"max_work":max_work,"rows":rows})
    return raw if len(raw)<=MAX_BYTES else None

def check_specialized(program,plan,raw,*,references=None,max_work=2_000_000):
    inputs(program,plan,max_work)
    invalid=SpecializedCheck("invalid")
    if type(raw) is not bytes or len(raw)>MAX_BYTES:return invalid
    refs=_refs(program,plan,references)
    try:
        obj=json.loads(raw,object_pairs_hook=unique_object);ident=_identity(program,plan,refs)
        if type(obj) is not dict or set(obj)!=set(ident)|{"max_work","rows"} or canonical(obj)!=raw:return invalid
        if canonical({k:obj[k] for k in ident})!=canonical(ident):return invalid
        declared=obj["max_work"];inputs(program,plan,declared)
        if declared>max_work:return SpecializedCheck("exhausted")
        rows=obj["rows"]
        if type(rows) is not list or len(rows)!=len(plan.claims):return invalid
        q=declared//len(rows)
        for c,row in zip(plan.claims,rows,strict=True):
            if type(row) is not dict or set(row)!={"name","route","verdict","work"} or row["name"]!=c.name or type(row["route"]) is not str or row["verdict"] not in ("PASS","FAIL","INCONCLUSIVE","UNSUPPORTED"):return invalid
            if type(row["work"]) is not int or not 0<=row["work"]<=q:return invalid
        clifford=all(o.gate not in ("t","tdg") for o in program.operations);verdicts=[];routes=[];works=[]
        for c,row in zip(plan.claims,rows,strict=True):
            route,v,work=_row(program,c,refs,q,clifford,checking=True)
            if type(row["work"]) is not int or not 0<=row["work"]<=q or (route,v,work)!=(row["route"],row["verdict"],row["work"]):return invalid
            routes.append(route);verdicts.append(v);works.append(work)
        return SpecializedCheck("valid" if all(v in ("PASS","FAIL") for v in verdicts) else "partial",tuple(verdicts),tuple(routes),tuple(works))
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):return invalid

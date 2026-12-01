"""Versioned portable reports for the independent Clifford profile.

Producer verdict and replay status are separate. No certificate means no
independent determination. The report is not signed, and does not prove
resource usage or the correctness of the Python implementation.
"""
import json
from dataclasses import dataclass
from .models import ProgramIR,Observable,canonical,unique_object
from .contracts import ContractIR,Claim
from .engine_selection import verify
from . import portable_clifford as _clifford
from .portable_clifford import produce,replay,MAX_TRACE

SCHEMA="qcontract.clifford-report/v1"
MAX_BYTES=8_000_000
MAX_WORK=2_000_000

def inputs(program,plan,work):
    if type(program) is not ProgramIR or type(plan) is not ContractIR or program.width!=plan.width:
        raise ValueError("matching typed program and plan required")
    if type(work) is not int or not 1<=work<=MAX_WORK:raise ValueError("work cap")

def identity(program,plan):
    return {"schema":SCHEMA,"profile":"ideal-static-clifford","engine":"wide-clifford/v1",
            "program":program.digest,"contract":plan.digest,"width":program.width}

def make_report(program,plan,*,max_work=MAX_WORK,evidence_work=MAX_WORK):
    inputs(program,plan,max_work);inputs(program,plan,evidence_work)
    results=verify(program,plan,engine="wide-clifford",max_work=max_work)
    return _report_from_verdicts(program,plan,results,max_work=max_work,evidence_work=evidence_work)

def _report_from_verdicts(program,plan,results,*,max_work=MAX_WORK,evidence_work=MAX_WORK):
    """Internal producer only; callers must independently replay before trust."""
    inputs(program,plan,max_work);inputs(program,plan,evidence_work)
    ident=identity(program,plan)
    quota=max_work//len(plan.claims)
    if len(results)!=len(plan.claims):raise ValueError("verdict count")
    for c,r in zip(plan.claims,results,strict=True):
        if (r.name!=c.name or r.program_digest!=ident["program"] or r.quota!=quota
                or r.route not in ("wide-clifford","unsupported")):
            raise ValueError("verdict identity")
    report={**ident,"max_work":max_work,"evidence_work":evidence_work,"rows":[]}
    # Reserve all mandatory metadata before admitting optional certificates.
    # Otherwise an earlier certificate can consume the space needed by
    # later mandatory rows, causing a fail-closed but avoidable cap error.
    rows=report["rows"]
    for claim,r in zip(plan.claims,results,strict=True):
        rows.append({"name":claim.name,"status":r.status,"route":r.route,
                     "quota":r.quota,"logical_work":r.logical_work,
                     "image":None,"evidence":None})
    remaining=evidence_work
    size=len(canonical(report))
    if size>MAX_BYTES:raise ValueError("report byte cap")
    n=len(program.operations)
    for claim,r,row in zip(plan.claims,results,rows,strict=True):
        if (r.status not in ("PASS","FAIL") or type(claim) is not Claim or
                n>MAX_TRACE or remaining<max(1,n)):
            continue
        actual=r.detail.image
        payload=_clifford._produce_report_object(program,Claim("image","transition",claim.after,actual),ident["program"],max_work=max(1,n))
        remaining-=n
        if payload is None:continue
        enriched={**row,"image":[actual.x,actual.z,actual.sign],"evidence":payload}
        delta=len(canonical(enriched))-len(canonical(row))
        if size+delta<=MAX_BYTES:
            row.update(enriched)
            size+=delta
    raw=canonical(report)
    if len(raw)!=size:raise ArithmeticError("canonical report accounting")
    if len(raw)>MAX_BYTES:raise ValueError("report byte cap")
    return raw

@dataclass(frozen=True,slots=True)
class CheckedRow:
    name:str
    status:str
    verdict:str|None=None

@dataclass(frozen=True,slots=True)
class CheckedReport:
    status:str
    rows:tuple[CheckedRow,...]=()

def check_report(program,plan,raw,*,max_work=MAX_WORK):
    inputs(program,plan,max_work)
    invalid=CheckedReport("invalid")
    if type(raw) is not bytes or len(raw)>MAX_BYTES:return invalid
    try:
        obj=json.loads(raw,object_pairs_hook=unique_object)
        expected=identity(program,plan)
        if type(obj) is not dict or set(obj)!=set(expected)|{"max_work","evidence_work","rows"}:
            return invalid
        if canonical(obj)!=raw or canonical({k:obj[k] for k in expected})!=canonical(expected):
            return invalid
        inputs(program,plan,obj["max_work"]);inputs(program,plan,obj["evidence_work"])
        rows=obj["rows"]
        if type(rows) is not list or len(rows)!=len(plan.claims):return invalid
        remaining=max_work;checked=[];quota=obj["max_work"]//len(rows)
        for claim,row in zip(plan.claims,rows):
            if type(row) is not dict or set(row)!={"name","status","route","quota","logical_work","image","evidence"}:
                return invalid
            if (row["name"]!=claim.name or row["status"] not in ("PASS","FAIL","UNSUPPORTED","INCONCLUSIVE")
                    or row["route"] not in ("wide-clifford","unsupported")
                    or type(row["quota"]) is not int or row["quota"]!=quota
                    or type(row["logical_work"]) is not int or not 0<=row["logical_work"]<=quota):
                return invalid
            cert,actual=row["evidence"],row["image"]
            if cert is None and actual is None:
                checked.append(CheckedRow(claim.name,"unavailable"))
                continue
            if (type(claim) is not Claim or type(actual) is not list or len(actual)!=3 or
                    type(cert) is not dict or row["status"] not in ("PASS","FAIL") or
                    row["route"]!="wide-clifford"):
                return invalid
            n=len(program.operations)
            if quota<max(1,n) or row["logical_work"]!=n:return invalid
            if remaining<max(1,n):
                checked.append(CheckedRow(claim.name,"exhausted"));continue
            image=Observable(program.width,*actual)
            inner=Claim("image","transition",claim.after,image)
            if len(raw)<=_clifford.MAX_BYTES:
                result=_clifford._replay_canonical_report_child(program,inner,cert,expected["program"],max_work=max(1,n))
            else:
                result=replay(program,inner,canonical(cert),max_work=max(1,n))
            remaining-=result.checked_steps
            if result.status!="valid" or result.verdict!="PASS":return invalid
            verdict=("PASS" if image==claim.before else "FAIL") if claim.domain=="transition" else (
                "PASS" if image.x==0 and image.sign==0 else "FAIL")
            if verdict!=row["status"]:return invalid
            checked.append(CheckedRow(claim.name,"valid",verdict))
        status="valid" if all(r.status=="valid" for r in checked) else "partial"
        return CheckedReport(status,tuple(checked))
    except (ValueError,TypeError,RecursionError,OverflowError,UnicodeError):
        return invalid

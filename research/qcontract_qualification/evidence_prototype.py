"""Research-only prototype. No exported SDK API and no monkey-patching of the wheel.
Structured replay is reachable only after checking canonical outer bytes, unique
keys, size and identity. A canonical nested dictionary is a subtree of that
outer serialization; its canonical byte length cannot exceed the outer length.
If the nested limit is smaller than the outer actual size, fall back to baseline.
"""
import json
from qcontract_v0_preview import portable_report as pr,portable_clifford as pc
from qcontract_v0_preview.models import Observable,canonical,unique_object
from qcontract_v0_preview.contracts import Claim
from qcontract_v0_preview.portable_report import CheckedRow,CheckedReport,inputs,identity,MAX_WORK,MAX_TRACE
from qcontract_v0_preview.portable_clifford import Replay,validate_inputs,read_o,independent_step
from qcontract_v0_preview.wide_clifford import admit,_image_admitted

def certificate_identity(program,claim,digest):
    return {"schema":pc.SCHEMA,"program_digest":digest,"claim":claim.to_data(),"width":program.width}

def produce_object(program,claim,digest,*,max_work):
    validate_inputs(program,claim,max_work)
    if len(program.operations)>pc.MAX_TRACE:return None
    if not admit(program,claim.after,max_work):return None
    r=_image_admitted(program,claim.after,max_work,True,digest)
    if r.status!="PASS":return None
    payload={**certificate_identity(program,claim,digest),
             "verdict":"PASS" if r.image==claim.before else "FAIL","trace":[pc.data(o) for o in r.trace]}
    # Preserve certificate cap independently of outer report cap.
    if len(canonical(payload))>pc.MAX_BYTES:raise ValueError("certificate size")
    return payload

def incremental_report(program,plan,results,*,max_work=MAX_WORK,evidence_work=MAX_WORK,reuse_identity=False):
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
    rows=report["rows"];remaining=evidence_work
    size=len(canonical(report))
    for claim,r in zip(plan.claims,results):
        row={"name":claim.name,"status":r.status,"route":r.route,
             "quota":r.quota,"logical_work":r.logical_work,"image":None,"evidence":None}
        n=len(program.operations)
        if (r.status in ("PASS","FAIL") and type(claim) is Claim and
                n<=MAX_TRACE and remaining>=max(1,n)):
            actual=r.detail.image
            inner=Claim("image","transition",claim.after,actual)
            payload=produce_object(program,inner,ident["program"],max_work=max(1,n)) if reuse_identity else None
            if not reuse_identity:
                raw=pc.produce(program,inner,max_work=max(1,n))
                payload=None if raw is None else json.loads(raw)
            remaining-=n
            if payload is not None:
                row["image"]=[actual.x,actual.z,actual.sign]
                row["evidence"]=payload
        comma=int(bool(rows))
        row_size=len(canonical(row))
        if size+comma+row_size>pr.MAX_BYTES:
            row["image"]=row["evidence"]=None
            row_size=len(canonical(row))
        rows.append(row)
        size+=comma+row_size
    raw=canonical(report)
    assert len(raw)==size
    if len(raw)>pr.MAX_BYTES:raise ValueError("report byte cap")
    return raw


def _nested_replay(program,claim,obj,digest,*,max_work=2_000_000):
    validate_inputs(program,claim,max_work)
    if len(program.operations)>MAX_TRACE or any(o.gate in ("t","tdg") for o in program.operations):
        return Replay("unavailable")
    try:
        if type(obj) is not dict or set(obj)!={"schema","program_digest","claim","width","verdict","trace"}:
            return Replay("invalid")
        # Canonical bytes comparison rejects bool/int aliasing and all identity drift.
        expected=certificate_identity(program,claim,digest)
        if canonical({k:obj[k] for k in expected})!=canonical(expected):
            return Replay("invalid")
        trace=obj["trace"]
        if type(trace) is not list or len(trace)!=len(program.operations) or obj["verdict"] not in ("PASS","FAIL"):
            return Replay("invalid")
        if len(trace)>max_work:return Replay("exhausted")
        current=claim.after
        checked=0
        for op,row in zip(reversed(program.operations),trace):
            got=read_o(program.width,row)
            if independent_step(current,op)!=got:
                return Replay("invalid",checked_steps=checked)
            current=got;checked+=1
        want="PASS" if current==claim.before else "FAIL"
        if want!=obj["verdict"]:return Replay("invalid",checked_steps=checked)
        return Replay("valid",want,checked)
    except (ValueError,TypeError,RecursionError,UnicodeError,OverflowError):
        return Replay("invalid")

def structured_check(program,plan,raw,*,max_work=MAX_WORK):
    inputs(program,plan,max_work)
    invalid=CheckedReport("invalid")
    if type(raw) is not bytes or len(raw)>pr.MAX_BYTES:return invalid
    # Only accept structured nested evidence after the original complete outer canonical check.
    if len(raw)>pc.MAX_BYTES:return pr.check_report(program,plan,raw,max_work=max_work)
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
            result=_nested_replay(program,Claim("image","transition",claim.after,image),cert,expected["program"],max_work=max(1,n))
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


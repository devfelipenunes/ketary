"""Bind route-neutral summaries to optional independent Clifford replay.

Native engine reports are claims, not certificates. Only independent
replay can return a checked mathematical verdict. No signature or proof
of resource usage is implied.
"""
import json
from .models import canonical,unique_object
from .engine_selection import select
from .contracts import ContractIR
from .models import ProgramIR
from .verification_summary import summarize,semantic_id,SCHEMA as SUMMARY_SCHEMA
from .portable_report import make_report,check_report
from .domains import NamedDomain,Equivalent,RelativeAction

SCHEMA="qcontract.evidence-envelope/v1"
MAX_BYTES=10_000_000
STATUSES={"PASS","FAIL","INCONCLUSIVE","UNSUPPORTED"}

def make_envelope(program,plan,*,engine="wide-clifford",references=None,max_work=2_000_000,evidence_work=2_000_000):
    summary=summarize(program,plan,engine=engine,references=references,max_work=max_work)
    route=select(program,plan,engine=engine).engine
    cert=json.loads(make_report(program,plan,max_work=max_work,evidence_work=evidence_work)) if route=="wide-clifford" else None
    raw=canonical({"schema":SCHEMA,"summary":summary,"clifford_report":cert})
    if len(raw)>MAX_BYTES:raise ValueError("evidence byte cap")
    return raw

def check_envelope(program,plan,raw,*,max_work=2_000_000):
    if type(program) is not ProgramIR or type(plan) is not ContractIR or program.width!=plan.width:
        raise ValueError("typed matching program and plan")
    if type(max_work) is not int or not 1<=max_work<=2_000_000:
        raise ValueError("checker work cap")
    invalid={"status":"invalid","rows":[]}
    if type(raw) is not bytes or len(raw)>MAX_BYTES:return invalid
    try:
        obj=json.loads(raw,object_pairs_hook=unique_object)
        if type(obj) is not dict or set(obj)!={"schema","summary","clifford_report"} or obj["schema"]!=SCHEMA or canonical(obj)!=raw:
            return invalid
        s=obj["summary"]
        if type(s) is not dict or set(s)!={"schema","program","contract","width","requested_engine","requested_query_budget","scope","rows"}:
            return invalid
        if s["schema"]!=SUMMARY_SCHEMA or s["program"]!=program.digest or s["contract"]!=plan.digest or type(s["width"]) is not int or s["width"]!=program.width:
            return invalid
        if s["scope"]!="ideal admitted semantics; summary not an independently replayed certificate":
            return invalid
        budget=s["requested_query_budget"]
        if type(budget) is not int or not 1<=budget<=2_000_000:return invalid
        route=select(program,plan,engine=s["requested_engine"]).engine
        rows=s["rows"]
        if type(rows) is not list or len(rows)!=len(plan.claims):return invalid
        quota=budget//len(rows)
        checked=[]
        for c,r in zip(plan.claims,rows):
            if type(r) is not dict or set(r)!={"name","semantic_id","status","route","references","evidence","resources"}:
                return invalid
            refs=[c.specification.reference.program_digest] if type(c) is NamedDomain and type(c.specification) in (Equivalent,RelativeAction) else []
            if r["name"]!=c.name or r["semantic_id"]!=semantic_id(plan.width,c) or r["references"]!=refs or r["status"] not in STATUSES or r["route"]!=route:
                return invalid
            if canonical(r["evidence"])!=canonical({"kind":"engine-result-only","independently_replayed":False}):
                return invalid
            resource=r["resources"]
            if type(resource) is not dict or set(resource)!={"reserved_query_work","reported_query_work","unit","preparation"}:
                return invalid
            if type(resource["reserved_query_work"]) is not int or resource["reserved_query_work"]!=quota:
                return invalid
            work=resource["reported_query_work"]
            if route=="native":
                if work is not None or resource["unit"]!="native-policy-units" or resource["preparation"]!="not-reported":return invalid
            else:
                if type(work) is not int or not 0<=work<=quota or resource["preparation"]!="not-separately-metered":return invalid
                if resource["unit"]!=("gate-visits" if route=="wide-clifford" else "not-applicable"):return invalid
            if route=="unsupported" and (r["status"]!="UNSUPPORTED" or work!=0):return invalid
            checked.append({"name":c.name,"claimed_status":r["status"],"replay_status":"unavailable","checked_verdict":None})
        cert=obj["clifford_report"]
        if cert is not None:
            if route!="wide-clifford" or type(cert) is not dict or cert.get("max_work")!=budget:return invalid
            replayed=check_report(program,plan,canonical(cert),max_work=max_work)
            if replayed.status=="invalid":return invalid
            for target,claim,rawrow in zip(checked,replayed.rows,cert["rows"]):
                if target["claimed_status"]!=rawrow["status"]:return invalid
                target["replay_status"]=claim.status
                target["checked_verdict"]=claim.verdict
        status="valid" if all(r["replay_status"]=="valid" for r in checked) else "partial"
        return {"status":status,"rows":checked}
    except (ValueError,TypeError,KeyError,AttributeError,RecursionError,OverflowError,UnicodeError):
        return invalid

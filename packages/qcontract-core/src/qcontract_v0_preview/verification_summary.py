"""Versioned summary for every admitted verifier route, not a certificate."""
import hashlib
from .models import canonical,ProgramIR
from .contracts import ContractIR
from .preview import verify
from .domains import NamedDomain,Equivalent,RelativeAction

SCHEMA="qcontract.verification-summary/v1"

def semantic_id(width,claim):
    # Name-independent identity within this exact serialized semantic schema.
    data=claim.to_data()
    del data["name"]
    return hashlib.sha256(canonical({"schema":"qcontract.obligation/v1","width":width,"claim":data})).hexdigest()

def summarize(program,plan,*,engine="wide-clifford",references=None,max_work=2_000_000):
    if type(program) is not ProgramIR or type(plan) is not ContractIR:
        raise TypeError("typed program and contract")
    results=verify(program,plan,engine=engine,references=references,max_work=max_work)
    if len(results)!=len(plan.claims):raise RuntimeError("result cardinality mismatch")
    digest=program.digest
    rows=[]
    for c,r in zip(plan.claims,results):
        if c.name!=r.name or r.program_digest!=digest:
            raise RuntimeError("result binding mismatch")
        refs=[]
        if type(c) is NamedDomain and type(c.specification) in (Equivalent,RelativeAction):
            refs.append(c.specification.reference.program_digest)
        rows.append({"name":c.name,"semantic_id":semantic_id(plan.width,c),
                     "status":r.status,"route":r.route,"references":refs,
                     "evidence":{"kind":"engine-result-only","independently_replayed":False},
                     "resources":{"reserved_query_work":r.quota,"reported_query_work":r.logical_work,
                                  "unit":"gate-visits" if r.route=="wide-clifford" else
                                         ("native-policy-units" if r.route=="native" else "not-applicable"),
                                  "preparation":"not-reported" if r.route=="native" else "not-separately-metered"}})
    return {"schema":SCHEMA,"program":digest,"contract":plan.digest,
            "width":program.width,"requested_engine":engine,"requested_query_budget":max_work,
            "scope":"ideal admitted semantics; summary not an independently replayed certificate",
            "rows":rows}

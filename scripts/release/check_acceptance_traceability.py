"""Validate historical mapping coverage without promoting acceptance verdicts."""
from collections import Counter
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[2]
DOCS=ROOT/"docs"

def table(path,pattern):
    out={}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):continue
        cells=[x.strip() for x in line[1:-1].split("|")]
        if not re.fullmatch(pattern,cells[0]):continue
        if cells[0] in out:raise ValueError("duplicate ID: "+cells[0])
        out[cells[0]]=cells[1:]
    return out

def audit():
    hist=table(DOCS/"qcontract-alpha-execution-register.md",r"[A-Z][0-9]+")
    cross=table(DOCS/"qcontract/v0-historical-crosswalk.md",r"[A-Z][0-9]+")
    audit_ids=table(DOCS/"qcontract/v0-historical-crosswalk.md",r"audit:[A-Z][0-9]+")
    ledger=table(DOCS/"qcontract/v0-acceptance-ledger.md",r"W\d+\.\d+")
    if len(hist)!=121 or set(hist)!=set(cross):raise ValueError("historical ID coverage")
    if len(ledger)!=60 or len(audit_ids)!=20:raise ValueError("criterion count")
    mapped=set()
    for key,row in cross.items():
        if row[:2]!=hist[key][:2]:raise ValueError("historical requirement or status changed: "+key)
        targets=[x.strip() for x in row[2].split(",")]
        if not targets or len(targets)!=len(set(targets)) or not set(targets)<=set(ledger):
            raise ValueError("invalid criterion reference: "+key)
        mapped.update(targets)
    groups={k.split(".")[0] for k in ledger}
    for key,row in audit_ids.items():
        if not set(row[0].split("/"))<=set(ledger)|groups:raise ValueError("invalid audit mapping: "+key)
    product=table(DOCS/"qcontract/product-acceptance-crosswalk.md",r"W\d+\.\d+")
    assert set(product)==set(ledger),"product criterion coverage"
    scoped_overrides={"W01.02","W02.01","W09.02","W10.03"}
    assert all(row[0]==("verified" if key in scoped_overrides else ledger[key][1])
               for key,row in product.items()),"unexpected disposition change"
    counts=dict(Counter(row[0] for row in product.values()))
    assert counts=={"verified":14,"partial":39,"pending":2,"external":5}
    # Every partial criterion must appear exactly once in the checkpoint review.
    review=(DOCS/"qcontract/product-acceptance-crosswalk.md").read_text(encoding="utf-8").split("## Checkpoint update",1)[1]
    grouped=[]
    for line in review.splitlines():
        if line.startswith("| W"):
            grouped.extend(re.findall(r"W\d+\.\d+",line.split("|")[1]))
    assert len(grouped)==len(set(grouped))==39
    assert set(grouped)=={key for key,row in product.items() if row[0]=="partial"}
    return {"product_dispositions":counts,"reviewed_partial_criteria":len(grouped),"historical":len(hist),"audit":len(audit_ids),"criteria":len(ledger),
            "historical_status_counts":dict(Counter(r[0] for r in hist.values())),
            "mapped_criteria":len(mapped),"criteria_without_historical_mapping":sorted(set(ledger)-mapped),
            "scope":"structural coverage and unchanged requirements; no semantic approval or acceptance promotion"}

if __name__=="__main__":print(json.dumps(audit(),indent=2))

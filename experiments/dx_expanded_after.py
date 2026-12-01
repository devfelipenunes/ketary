"""Compare existing expanded task source with named plans on identical fixtures.

Run in one installed candidate environment; this measures authoring shape,
not speed or human productivity. The original expanded corpus is unchanged.
"""
import json,runpy,sys,hashlib
from pathlib import Path

def need(ok,msg):
    if not ok:raise RuntimeError(msg)

def main():
    baseline,out=map(Path,sys.argv[1:])
    ns=runpy.run_path(str(Path(__file__).with_name("dx_expanded_corpus.py")))
    frozen=runpy.run_path(str(Path(__file__).with_name("dx_calibration_v0.py")))
    original=ns["composed_sources"]
    def ergonomic(n,row):
        src=original(n,row)
        old=src["qcontract"]
        lines=old.splitlines()
        idx=next(i for i,x in enumerate(lines) if x.startswith("intent = "))
        spec=row["requirements"];width=row["width"]
        if row["kind"]=="state":
            # Signed labels remain names too; ** retains nonidentifier names.
            labels=dict((x,x) for x in spec)
            need(len(labels)==len(spec),"duplicate state names")
            args=", ".join(k+"="+repr(v) for k,v in labels.items()) if all(k.isidentifier() and not __import__("keyword").iskeyword(k) for k in labels) else "**"+repr(labels)
            expression=f"ContractIR.states({width}, {args})"
        else:
            args={str(i):tuple(pair) for i,pair in enumerate(spec)}
            expression=f"ContractIR.transitions({width}, **{args!r})"
        lines[idx]="intent = "+expression
        lines[0]="from qcontract import Circuit, ContractIR, verify"
        new="\n".join(lines)+"\n"
        a={};b={};exec(compile(old,"before","exec"),a);exec(compile(new,"after","exec"),b)
        need(a["intent"]==b["intent"] and a["intent"].to_json()==b["intent"].to_json() and a["intent"].digest==b["intent"].digest,row["task"]+" intent drift")
        return {**src,"qcontract":new}
    ns["matched"].__globals__["composed_sources"]=ergonomic
    out.mkdir(parents=True,exist_ok=True)
    rows=ns["matched"](frozen,out)
    extras=ns["operational"]()
    previous=json.loads((baseline/"results.json").read_text())
    compare=[];norm=lambda x:json.dumps(x,sort_keys=True)
    need(len(rows)==len(previous["matched"])==20,"task count")
    for a,b in zip(previous["matched"],rows,strict=True):
        need(norm({k:v for k,v in a.items() if k!="source_metrics"})==norm({k:v for k,v in b.items() if k!="source_metrics"}),"fixture/verdict drift "+a["task"])
        need(a["source_metrics"]["qiskit"]==b["source_metrics"]["qiskit"],"control changed")
        compare.append(dict(task=a["task"],category=a["category"],before=a["source_metrics"]["qcontract"],after=b["source_metrics"]["qcontract"],qiskit=b["source_metrics"]["qiskit"]))
    need(norm(previous["operational"])==norm(extras),"operational drift")
    totals={arm:{metric:sum(r[arm][metric] for r in compare) for metric in ("lines","tokens","characters","statements")} for arm in ("before","after","qiskit")}
    categories={cat:{arm:sum(r[arm]["tokens"] for r in compare if r["category"]==cat) for arm in totals} for cat in ("basic","algorithm","verification","composition")}
    report=dict(schema="qcontract.dx-expanded-after/v1",scope="authored source complexity, not developer time or independent study",baseline_sha256=hashlib.sha256((baseline/"results.json").read_bytes()).hexdigest(),comparisons=compare,totals=totals,categories=categories,matched=rows,operational=extras)
    (out/"results.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(dict(totals=totals,categories=categories,claims_per_arm=sum(len(c["expected"]) for r in rows for c in r["cases"]),operational=len(extras),wins=sum(r["after"]["tokens"]<r["qiskit"]["tokens"] for r in compare))))
if __name__=="__main__":main()

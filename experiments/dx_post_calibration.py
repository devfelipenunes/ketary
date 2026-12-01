"""Repeat frozen pre-DX fixtures with ergonomic source, retaining independent oracle."""
import hashlib,json,runpy,sys
from pathlib import Path

def need(ok,msg):
    if not ok:raise RuntimeError(msg)

def main():
    baseline,out=map(Path,sys.argv[1:])
    ns=runpy.run_path(str(Path(__file__).with_name("dx_calibration_v0.py")))
    original=ns["sources"]
    def ergonomic(width,kind,spec,compose=False):
        src=original(width,kind,spec,compose=compose)
        old=src["qcontract"]
        new=old.replace("ContractIR, Observable, ","ContractIR, ").replace("Observable.from_label(x)","x").replace("Observable.from_label(a)","a").replace("Observable.from_label(b)","b")
        if compose:
            tail="""    program = module.then(module.adjoint())
    tail = Circuit(2)
    for gate,wires in ops[6:]:
        tail.append(gate,*wires)
    program = program.then(tail.snapshot())"""
            replacement="""    circuit = Circuit.from_program(module.then(module.adjoint()))
    for gate,wires in ops[6:]:
        circuit.append(gate,*wires)
    program = circuit.snapshot()"""
            need(tail in new,"composition template changed")
            new=new.replace(tail,replacement)
        need(new!=old and "Observable.from_label" not in new,"unchanged candidate source")
        a={};b={}
        exec(compile(old,"old","exec"),a);exec(compile(new,"new","exec"),b)
        need(a["intent"].to_json()==b["intent"].to_json() and a["intent"].digest==b["intent"].digest,"intent identity changed")
        return {**src,"qcontract":new}
    ns["paired"].__globals__["sources"]=ergonomic
    out.mkdir(parents=True,exist_ok=True)
    rows=ns["paired"](out);extras=ns["supplemental"]()
    old=json.loads((baseline/"results.json").read_text())
    need(len(rows)==len(old["tasks"])==5,"task count")
    comparisons=[]
    for a,b in zip(old["tasks"],rows,strict=True):
        keys=("task","width","kind","requirements")
        # JSON normalization makes tuple-valued fixture fields comparable.
        canonical=lambda obj:json.dumps(obj,sort_keys=True)
        need(canonical({k:a[k] for k in keys})==canonical({k:b[k] for k in keys}),"task drift")
        need(a["source_metrics"]["qiskit"]==b["source_metrics"]["qiskit"],"Qiskit control changed")
        need(len(a["cases"])==len(b["cases"])==4,"case count")
        for x,y in zip(a["cases"],b["cases"],strict=True):
            keys=("variant","operations","expected","verdicts")
            need(canonical({k:x[k] for k in keys})==canonical({k:y[k] for k in keys}),"fixture or verdict drift")
        comparisons.append({"task":a["task"],"before":a["source_metrics"]["qcontract"],"after":b["source_metrics"]["qcontract"],"qiskit":b["source_metrics"]["qiskit"]})
    for k in ("checked_rewrite","run_checked","replay","qiskit_roundtrip","four_statuses"):
        need(old["supplemental"][k]==extras[k],"supplemental parity "+k)
    before=old["supplemental"]["rejections"];after=extras["rejections"]
    need([(x["label"],x["exception"]) for x in before]==[(x["label"],x["exception"]) for x in after],"negative controls changed")
    need(len({x["message"] for x in after[:3]})==3,"diagnostic distinction")
    need(all(status in row["message"] for status,row in zip(("FAIL","INCONCLUSIVE","UNSUPPORTED"),after[:3])),"diagnostic content")
    totals={arm:{metric:sum(r[arm][metric] for r in comparisons) for metric in ("lines","tokens","characters","statements")} for arm in ("before","after","qiskit")}
    result={"schema":"qcontract.dx-after-calibration/v1","scope":"authored source/fixture parity and machine timings; not human productivity","baseline_sha256":hashlib.sha256((baseline/"results.json").read_bytes()).hexdigest(),"tasks":rows,"supplemental":extras,"comparisons":comparisons,"totals":totals,"diagnostic_messages_before":len({r["message"] for r in before[:3]}),"diagnostic_messages_after":len({r["message"] for r in after[:3]})}
    (out/"results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({"totals":totals,"tasks":len(rows),"claims_per_arm":sum(len(c["expected"]) for r in rows for c in r["cases"]),"diagnostic_messages_before":result["diagnostic_messages_before"],"diagnostic_messages_after":result["diagnostic_messages_after"]}))
if __name__=="__main__":main()

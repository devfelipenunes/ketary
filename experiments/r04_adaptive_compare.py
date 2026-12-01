import json,sys,statistics
from pathlib import Path
def main(a,b,out):
    x,y=[json.loads(Path(p).read_text()) for p in (a,b)]
    cap_improvements=[]
    for old,new in zip(x["rows"],y["rows"],strict=True):
        if old==new:continue
        assert all(old[k]==new[k] for k in ("width","family","n","density")), (old,new)
        assert old.get("status")=="rejected-by-cap" and old.get("evidence_error")=="report byte cap", (old,new)
        assert new.get("status")=="partial" and "evidence" in new and "evidence_error" not in new, (old,new)
        cap_improvements.append({k:old[k] for k in ("width","family","n","density")})
    assert cap_improvements,"expected to exercise the previously observed cap rejection"
    assert x["controls"]==y["controls"] and y["basis_selected"]>0
    rows=[]
    for r,s in zip(x["benchmarks"],y["benchmarks"],strict=True):
        assert all(r[k]==s[k] for k in ("width","family","n","density"))
        rows.append({**{k:r[k] for k in ("width","family","n","density")},"ratio":{k:r["medians_ns"][k]/s["medians_ns"][k] for k in r["medians_ns"]}})
    eligible=[r for r in rows if r["density"]=="sparse" and r["n"]>=32]
    other=[r for r in rows if r not in eligible]
    report={"schema":"qcontract.r04-adaptive-comparison/v1","controls":x["controls"],"identical_summary_evidence_records":len(x["rows"])-len(cap_improvements),"intentional_cap_improvements":cap_improvements,"basis_selected":y["basis_selected"],"eligible":len(eligible),"cold_wins":sum(r["ratio"]["cold_ns"]>1 for r in eligible),"warm_wins":sum(r["ratio"]["warm_ns"]>1 for r in eligible),"other_min_ratio":min(r["ratio"]["cold_ns"] for r in other),"eligible_median_ratio":{k:statistics.median(r["ratio"][k] for r in eligible) for k in ("cold_ns","warm_ns")},"rows":rows,"scope":"shared runner, separate process timing; no perf pass threshold or general speed claim"}
    Path(out).write_text(json.dumps(report));print(json.dumps({k:v for k,v in report.items() if k!="rows"}))
if __name__=="__main__":main(*sys.argv[1:])

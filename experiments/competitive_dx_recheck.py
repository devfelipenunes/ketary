"""Compare identical benchmark protocol on pre-DX and qualified #706 wheels."""
import json, statistics, sys
from pathlib import Path
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def main():
    before,after,out=map(Path,sys.argv[1:])
    a,b=[json.loads(p.read_text()) for p in (before,after)]
    for k in ("schema","suite","versions","affinity","python","platform"):
        need(a[k]==b[k],"environment/protocol drift "+k)
    need(len(a["rows"])==len(b["rows"]),"row count")
    by={}
    for x,y in zip(a["rows"],b["rows"],strict=True):
        need({k:v for k,v in x.items() if k!="routes"}=={k:v for k,v in y.items() if k!="routes"},"fixture drift")
        need(x["routes"].keys()==y["routes"].keys(),"route drift")
        for route,r in x["routes"].items():
            s=y["routes"][route]
            for k in ("outcomes","correct_determinate","wrong_determinate","unresolved","consistent"):
                need(r[k]==s[k],route+" "+k+" drift")
            need(r["wrong_determinate"]==0 and s["wrong_determinate"]==0,"false determination")
            for metric in ("setup_ns","prepared_ns","end_to_end_ns"):
                u,v=r[metric],s[metric]
                need(len(u)==len(v) and min(u+v)>0,"sample counts")
                by.setdefault(route,{}).setdefault(metric,[]).append(dict(before_ns=statistics.median(u),after_ns=statistics.median(v),before_p95_ns=sorted(u)[-1],after_p95_ns=sorted(v)[-1]))
    summary={}
    for route,metrics in by.items():
        summary[route]={}
        for metric,rows in metrics.items():
            ratios=[r["before_ns"]/r["after_ns"] for r in rows]
            summary[route][metric]=dict(cases=len(rows),median_ratio=statistics.median(ratios),min_ratio=min(ratios),max_ratio=max(ratios),after_slower_gt_10pct=sum(r<1/1.1 for r in ratios),before_ms=statistics.median(r["before_ns"] for r in rows)/1e6,after_ms=statistics.median(r["after_ns"] for r in rows)/1e6,median_case_sample_max_before_ms=statistics.median(r["before_p95_ns"] for r in rows)/1e6,median_case_sample_max_after_ms=statistics.median(r["after_p95_ns"] for r in rows)/1e6)
    result=dict(schema="qcontract.competitive-dx-recheck/v1",scope="same runner, sequential environments, exploratory; ratios include runner drift; sample maxima not population p95; no memory or human productivity measurement",suite=a["suite"],summary=summary)
    out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
if __name__=="__main__":main()

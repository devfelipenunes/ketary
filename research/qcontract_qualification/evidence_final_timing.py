"""Randomized paired end-to-end large report timings, exact bytes/results every run."""
import argparse,hashlib,json,math,random,statistics,sys,time
from pathlib import Path
from qualify_evidence_boundaries import make,SHA
from qcontract_v0_preview import verify,portable_report as pr
from evidence_prototype import incremental_report,structured_check
def main():
    ap=argparse.ArgumentParser();ap.add_argument("wheel");ap.add_argument("--width",type=int,required=True);ap.add_argument("--gates",type=int,required=True);ap.add_argument("--claims",type=int,required=True);ap.add_argument("--samples",type=int,default=7);a=ap.parse_args()
    assert hashlib.sha256(Path(a.wheel).read_bytes()).hexdigest()==SHA and sys.version_info[:2]==(3,12)
    p,plan=make(a.width,a.gates,a.claims);vs=verify(p,plan);raw=pr._report_from_verdicts(p,plan,vs);want=pr.check_report(p,plan,raw)
    def baseline():
        b=pr._report_from_verdicts(p,plan,vs);return b,pr.check_report(p,plan,b)
    def prototype():
        b=incremental_report(p,plan,vs,reuse_identity=True);return b,structured_check(p,plan,b)
    f={"baseline":baseline,"prototype":prototype};rng=random.Random(82710);rows=[]
    for fn in f.values():assert fn()==(raw,want)
    for _ in range(a.samples):
        order=list(f);rng.shuffle(order);row={"order":order}
        for key in order:
            t=time.perf_counter_ns();v=f[key]();row[key]=time.perf_counter_ns()-t;assert v==(raw,want)
        rows.append(row)
    ratios=[x["baseline"]/x["prototype"] for x in rows]
    print(json.dumps(dict(status="passed",width=a.width,gates=a.gates,claims=a.claims,bytes=len(raw),report_status=want.status,rows=rows,median_ns={k:statistics.median(x[k] for x in rows) for k in f},paired_median_ratio=statistics.median(ratios),paired_min_ratio=min(ratios),paired_max_ratio=max(ratios),scope="Shared CI, one fixed circuit per cell, descriptive paired statistics; excludes verify verdict production, not a dedicated benchmark."),indent=2))
if __name__=="__main__":main()

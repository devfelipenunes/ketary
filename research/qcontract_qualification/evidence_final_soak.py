"""Separate process per implementation and workload. Snapshot attribution is diagnostic."""
import argparse,gc,hashlib,json,resource,sys,time,tracemalloc
from pathlib import Path
from qualify_evidence_boundaries import make,SHA
from qcontract_v0_preview import verify,portable_report as pr
from evidence_prototype import incremental_report,structured_check
def main():
    ap=argparse.ArgumentParser();ap.add_argument("wheel");ap.add_argument("--route",choices=["baseline","prototype"],required=True);ap.add_argument("--count",type=int,required=True);a=ap.parse_args()
    assert hashlib.sha256(Path(a.wheel).read_bytes()).hexdigest()==SHA and sys.version_info[:2]==(3,12)
    assert a.count in (1000,10000)
    n,g,k=(64,128,8) if a.count==1000 else (8,16,2)
    p,plan=make(n,g,k);vs=verify(p,plan)
    raw=pr._report_from_verdicts(p,plan,vs);want=pr.check_report(p,plan,raw);assert want.status=="valid"
    def run():
        if a.route=="baseline":
            b=pr._report_from_verdicts(p,plan,vs);return b,pr.check_report(p,plan,b)
        b=incremental_report(p,plan,vs,reuse_identity=True);return b,structured_check(p,plan,b)
    for _ in range(32):assert run()==(raw,want)
    gc.collect();tracemalloc.start(8);start=tracemalloc.take_snapshot();points=[];t=time.monotonic()
    for i in range(a.count):
        assert run()==(raw,want)
        if (i+1)%(a.count//10)==0:
            gc.collect()
            current,peak=tracemalloc.get_traced_memory()
            points.append(dict(iteration=i+1,current=current,peak=peak,rss_highwater_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    gc.collect();end=tracemalloc.take_snapshot();current,peak=tracemalloc.get_traced_memory()
    diff=[dict(traceback=[str(x) for x in row.traceback],size_diff=row.size_diff,count_diff=row.count_diff) for row in end.compare_to(start,"traceback")[:20]]
    tracemalloc.stop()
    print(json.dumps(dict(status="passed",route=a.route,iterations=a.count,width=n,gates=g,claims=k,elapsed_seconds=time.monotonic()-t,current=current,peak=peak,points=points,attribution=diff,rss_highwater_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,scope="Instrumented finite diagnostic; 1000 and 10000 use different workloads, not comparable to each other. Snapshot tracking and harness included; no native leak proof."),indent=2))
if __name__=="__main__":main()

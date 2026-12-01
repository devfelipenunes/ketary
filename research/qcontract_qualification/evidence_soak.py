"""Fresh subprocesses, bounded repeated-use comparison, not dedicated or multi-hour."""
import argparse,gc,hashlib,json,resource,subprocess,sys,time,tracemalloc
from pathlib import Path
from qualify_evidence_boundaries import make,SHA
from qcontract_v0_preview import verify,portable_report as pr
from evidence_prototype import incremental_report,structured_check
def child(route,count):
    p,plan=make(64,128,8);vs=verify(p,plan)
    raw=pr._report_from_verdicts(p,plan,vs);want=pr.check_report(p,plan,raw)
    assert want.status=="valid"
    def run():
        if route=="baseline":
            b=pr._report_from_verdicts(p,plan,vs);return b,pr.check_report(p,plan,b)
        b=incremental_report(p,plan,vs,reuse_identity=True);return b,structured_check(p,plan,b)
    for _ in range(16):assert run()==(raw,want)
    gc.collect();tracemalloc.start();initial=tracemalloc.get_traced_memory()[0];points=[];start=time.monotonic()
    for i in range(count):
        assert run()==(raw,want)
        if (i+1)%64==0:
            gc.collect();points.append(dict(iteration=i+1,current=tracemalloc.get_traced_memory()[0],rss_highwater_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    return dict(route=route,iterations=count,seconds=time.monotonic()-start,initial=initial,current=current,peak=peak,points=points,rss_highwater_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
def main():
    p=argparse.ArgumentParser();p.add_argument("wheel");p.add_argument("--child",choices=["baseline","prototype"]);p.add_argument("--iterations",type=int,default=256);a=p.parse_args()
    assert hashlib.sha256(Path(a.wheel).read_bytes()).hexdigest()==SHA and sys.version_info[:2]==(3,12)
    assert a.iterations>=256 and a.iterations%64==0
    if a.child:print(json.dumps(child(a.child,a.iterations)));return
    rows=[json.loads(subprocess.check_output([sys.executable,__file__,a.wheel,"--child",route,"--iterations",str(a.iterations)])) for route in ("baseline","prototype")]
    print(json.dumps(dict(status="passed",rows=rows,scope="Fresh subprocess per route, instrumented Python allocations; aggregate process RSS high water. Finite repeated-use diagnostic, not long-duration or native leak proof."),indent=2))
if __name__=="__main__":main()

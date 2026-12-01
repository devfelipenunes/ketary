"""Compare exact canonical installed wheels on one shared runner per workload.
Fresh isolated interpreters, paired randomized order; no production or dedicated claim."""
import argparse,dataclasses,gc,hashlib,json,math,os,platform,random,resource,statistics,subprocess,sys,time,tracemalloc
from pathlib import Path
BASE="fa61c323c3edf76599324abb2fb8226c601ac120d10c3145492f8c53ddf30dbe"
CAND="8af56ec7c26e590a4ce378eeef448123690ae92a2164044cd38a2f2f325a3223"
def digest(b):return hashlib.sha256(b).hexdigest()
def worker(a):
    from qcontract_v0_preview import Circuit,Observable,transition,state_eigen
    from qcontract_v0_preview.contracts import ContractIR
    from qcontract_v0_preview.wide_clifford import image
    from qcontract_v0_preview.portable_report import make_report,check_report
    from qcontract_v0_preview.next_session import VerificationSession
    import qcontract_v0_preview
    assert Path(qcontract_v0_preview.__file__).is_relative_to(Path(sys.prefix))
    assert sys.version_info[:2]==(3,12)
    n,g,k=a.width,a.gates,a.claims
    rng=random.Random(81329+n+g);c=Circuit(n)
    for _ in range(g):
        gate=rng.choice(("h","s","sdg","x","z","cx"));w=rng.randrange(n)
        c.append(gate,*((w,(w+1+rng.randrange(n-1))%n) if gate=="cx" else (w,)))
    p=c.snapshot();claims=[]
    for i in range(k):
        o=Observable(n,rng.getrandbits(n),rng.getrandbits(n),i%2);b=image(p,o).image
        if i%4==0:claims.append(state_eigen(f"row-{i}-é",observable=o))
        elif i%4==1:claims.append(transition(f"row-{i}-é",before=Observable(n,b.x,b.z,b.sign^1),after=o))
        else:claims.append(transition(f"row-{i}-é",before=b,after=o))
    plan=ContractIR(n,tuple(claims));raw=make_report(p,plan);checked=check_report(p,plan,raw)
    assert checked.status in ("valid","partial")
    session=VerificationSession();no=session.evaluate(p,plan);yes=session.evaluate(p,plan,evidence=True)
    assert yes.wide_evidence is not None and yes.wide_evidence_status==checked.status
    # Session uses rounded work quota, so its evidence may not equal the public report.
    assert check_report(p,plan,yes.wide_evidence)==checked
    routes={"public_report":lambda:make_report(p,plan),"public_replay":lambda:check_report(p,plan,raw),
            "warm_session_evidence":lambda:session.evaluate(p,plan,evidence=True),
            "warm_session_plain":lambda:session.evaluate(p,plan)}
    expected={"public_report":raw,"public_replay":checked,"warm_session_evidence":yes,"warm_session_plain":no}
    for key,fn in routes.items():assert fn()==expected[key]
    order=list(routes);random.Random(90177+a.rep).shuffle(order)
    times={}
    for key in order:
        t=time.perf_counter_ns();v=routes[key]();times[key]=time.perf_counter_ns()-t
        assert v==expected[key]
    mem={}
    if a.memory:
        for key in order:
            gc.collect();tracemalloc.start()
            try:
                v=routes[key]();current,peak=tracemalloc.get_traced_memory()
                mem[key]=dict(current=current,peak=peak)
            finally:tracemalloc.stop()
            assert v==expected[key]
    return dict(timings=times,order=order,python_memory=mem,rss_highwater_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                python=sys.version,affinity=sorted(os.sched_getaffinity(0)),
                fingerprint=dict(public_sha256=digest(raw),public_bytes=len(raw),checked=dataclasses.asdict(checked),
                    session_sha256=digest(yes.wide_evidence),session_bytes=len(yes.wide_evidence),
                    session_summary=digest(yes.summary()),plain_summary=digest(no.summary())))
def stat(xs):
    s=sorted(xs);return dict(p50_ns=statistics.median(s),p95_ns=s[math.ceil(.95*len(s))-1],raw_ns=xs)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--width",type=int,required=True);p.add_argument("--gates",type=int,required=True);p.add_argument("--claims",type=int,required=True)
    p.add_argument("--worker",action="store_true");p.add_argument("--rep",type=int,default=0);p.add_argument("--memory",action="store_true")
    p.add_argument("--baseline-python");p.add_argument("--candidate-python");p.add_argument("--baseline-wheel");p.add_argument("--candidate-wheel")
    p.add_argument("--samples",type=int,default=7);a=p.parse_args()
    if a.worker:print(json.dumps(worker(a),sort_keys=True));return
    assert sys.version_info[:2]==(3,12) and a.samples>=7
    assert digest(Path(a.baseline_wheel).read_bytes())==BASE
    assert digest(Path(a.candidate_wheel).read_bytes())==CAND
    interpreters={"baseline":a.baseline_python,"candidate":a.candidate_python}
    assert all(interpreters.values())
    rng=random.Random(73291);rows=[];fingerprint=None
    for rep in range(a.samples):
        order=list(interpreters);rng.shuffle(order);row={"order":order}
        for key in order:
            cmd=[interpreters[key],"-I",str(Path(__file__).resolve()),"--worker","--width",str(a.width),"--gates",str(a.gates),"--claims",str(a.claims),"--rep",str(rep)]
            if rep==a.samples-1:cmd+=["--memory"]
            result=json.loads(subprocess.check_output(cmd))
            if fingerprint is None:fingerprint=result["fingerprint"]
            assert result["fingerprint"]==fingerprint
            row[key]=result
        rows.append(row)
    routes={}
    for key in rows[0]["baseline"]["timings"]:
        b=[r["baseline"]["timings"][key] for r in rows];c=[r["candidate"]["timings"][key] for r in rows]
        ratios=[x/max(1,y) for x,y in zip(b,c)]
        routes[key]=dict(baseline=stat(b),candidate=stat(c),paired_median_ratio=statistics.median(ratios),
                         paired_min_ratio=min(ratios),paired_max_ratio=max(ratios),candidate_faster=sum(x>y for x,y in zip(b,c)))
    print(json.dumps(dict(status="passed",width=a.width,gates=a.gates,claims=a.claims,samples=a.samples,
        baseline_wheel_sha256=BASE,candidate_wheel_sha256=CAND,fingerprint=fingerprint,routes=routes,rows=rows,
        platform=platform.platform(),dedicated_attested=False,
        scope="Installed canonical wheels; shared CI paired by runner, fresh process per route group, startup excluded, warm session. One fixed circuit per cell. Python memory diagnostic and aggregate process RSS, not dedicated performance or absence of leaks."),indent=2))
if __name__=="__main__":main()

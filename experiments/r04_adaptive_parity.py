"""Exact candidate vs frozen baseline session parity and warm/cold timings."""
import json,random,sys,time,statistics,hashlib
from pathlib import Path
from qcontract import Circuit,Observable,ContractIR,state_eigen,transition,verify
from qcontract.next_session import VerificationSession
from qcontract.wide_clifford import image
from qcontract.portable_report import check_report

def main(out,profile):
    rng=random.Random(2026120511);rows=[];bench=[];controls=0;selected=0
    for w in (16,64,192,512,1024):
        for family in ("chain","layered"):
            c=Circuit(w)
            for i in range(w):c.h(i)
            for i in range(w-1):c.cx(i,i+1)
            if family=="layered":
                for _ in range(3*w):
                    g=rng.choice(("h","s","sdg","x","z","cx"));getattr(c,g)(*rng.sample(range(w),2 if g=="cx" else 1))
            p=c.snapshot()
            for n in (1,8,32,64):
                for density in ("sparse","dense"):
                    qs=[Observable(w,1<<rng.randrange(w),0,rng.randrange(2)) if density=="sparse" else Observable(w,rng.getrandbits(w),rng.getrandbits(w),rng.randrange(2)) for _ in range(n)]
                    claims=tuple(state_eigen(f"q{i}",observable=o) if i%2 else transition(f"q{i}",before=image(p,o).image,after=o) for i,o in enumerate(qs))
                    plan=ContractIR(w,claims);s=VerificationSession();samples=[]
                    # Keep identical semantics and full logical work charges.
                    for budget in (1,max(1,len(p.operations)*n-1),min(2_000_000,len(p.operations)*n)):
                        got=s.evaluate(p,plan,max_work=budget)
                        expected=verify(p,plan,max_work=budget)
                        assert [(x.verdict,x.quota,x.logical_work) for x in got.rows]==[(x.status,x.quota,x.logical_work) for x in expected]
                        controls+=len(claims)
                        rows.append({"width":w,"family":family,"n":n,"density":density,"budget":budget,"summary":hashlib.sha256(got.summary()).hexdigest()})
                    s.clear()
                    if len(p.operations)<=4096:
                        try:
                            r=s.evaluate(p,plan,evidence=True)
                        except ValueError as exc:
                            # Frozen Alpha can exhaust the report byte cap. Preserve
                            # the exact fail-closed outcome in the parity comparison.
                            assert str(exc) in ("report byte cap","certificate size")
                            rows.append({"width":w,"family":family,"n":n,"density":density,"evidence_error":str(exc),"status":"rejected-by-cap"})
                        else:
                            if r.wide_evidence is not None:
                                ck=check_report(p,plan,r.wide_evidence)
                                assert ck.status==r.wide_evidence_status and ck.status!="invalid"
                            if r.wide_evidence is not None:
                                obj=json.loads(r.wide_evidence)
                                want=[v.status for v in verify(p,plan)]
                                assert [v["status"] for v in obj["rows"]]==want
                                assert [v["name"] for v in obj["rows"]]==[c.name for c in plan.claims]
                                assert len(ck.rows)==len(want)
                                for j,checked in enumerate(ck.rows):
                                    if checked.status=="valid":assert checked.verdict==want[j]
                                    else:assert checked.verdict is None
                            rows.append({"width":w,"family":family,"n":n,"density":density,"evidence":hashlib.sha256(r.wide_evidence or b"").hexdigest(),"status":r.wide_evidence_status})
                    if profile=="candidate":
                        basis=getattr(s._prepared,"basis",None)
                        if basis is not None:selected+=1
                        if density=="dense" or n<32:assert basis is None
                    for rep in range(5):
                        s=VerificationSession()
                        t=time.perf_counter_ns();r=s.evaluate(p,plan);cold=time.perf_counter_ns()-t
                        t=time.perf_counter_ns();r2=s.evaluate(p,plan);warm=time.perf_counter_ns()-t
                        assert r==r2
                        samples.append({"cold_ns":cold,"warm_ns":warm})
                    # Ensure an alternative program and clear cannot reuse old images.
                    other=Circuit(w).x(0).snapshot()
                    assert s.evaluate(other,plan).rows[0].verdict==verify(other,plan)[0].status
                    s.clear();assert s.evaluate(p,plan).summary()==r.summary()
                    bench.append({"width":w,"family":family,"n":n,"density":density,"medians_ns":{k:statistics.median(x[k] for x in samples) for k in samples[0]},"samples":samples})
    report={"schema":"qcontract.r04-adaptive-parity/v1","profile":profile,"controls":controls,"basis_selected":selected,"rows":rows,"benchmarks":bench,"scope":"same seeded inputs, separate installed core wheels; no production publication, shared CI, full session costs"}
    Path(out).write_text(json.dumps(report));print(json.dumps({k:v for k,v in report.items() if k not in ("rows","benchmarks")}))
if __name__=="__main__":main(sys.argv[1],sys.argv[2])

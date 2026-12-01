"""Byte parity, independent replay, and process-isolated memory measurement."""
import json,sys,random,time,statistics,subprocess,resource
from unittest.mock import patch
from qcontract_v0_preview import Circuit,Observable,ContractIR,state_eigen,transition,verify
from qcontract_v0_preview.next_session import VerificationSession
from qcontract_v0_preview.portable_report import make_report,check_report,_report_from_verdicts
from qcontract_v0_preview.models import canonical
from dataclasses import replace

def parity():
    rng=random.Random(583);count=0
    for n in (2,64,1024):
        for k in range(8):
            c=Circuit(n)
            for _ in range(k*4):
                g=rng.choice(("h","s","sdg","x","z","cx"));c.append(g,*rng.sample(range(n),2 if g=="cx" else 1))
            p=c.snapshot()
            plan=ContractIR(n,tuple(state_eigen(str(i),observable=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2))) for i in range(4)))
            for budget in (4,32,2000000):
                legacy=make_report(p,plan,max_work=budget)
                # Production path must not call the legacy verifier to recreate decisions.
                with patch("qcontract_v0_preview.portable_report.verify",side_effect=AssertionError("redundant verification")):
                    report=VerificationSession().evaluate(p,plan,max_work=budget,evidence=True)
                assert report.wide_evidence==legacy
                checked=check_report(p,plan,legacy)
                assert checked.status==report.wide_evidence_status
                count+=1
            v=verify(p,plan)
            for bad in (v[:-1],(replace(v[0],program_digest="bad"),)+v[1:],(replace(v[0],quota=0),)+v[1:]):
                try:_report_from_verdicts(p,plan,bad)
                except ValueError:pass
                else:raise AssertionError("invalid identity accepted")
                count+=1
    return count

def fixture(n,gates,claims):
    c=Circuit(n)
    for i in range(gates//2):c.h(i%n).h(i%n)
    p=c.snapshot()
    plan=ContractIR(n,tuple(state_eigen(str(i),observable=Observable(n,0,1<<i)) for i in range(claims)))
    return p,plan

def worker(n,gates,route):
    start=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    p,plan=fixture(n,gates,2)
    build=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    session=VerificationSession()
    def run():
        if route=="legacy":
            return check_report(p,plan,make_report(p,plan)).status
        if route=="session":
            return session.evaluate(p,plan,evidence=True).wide_evidence_status
        if route=="legacy-verify":
            return "valid" if all(r.status=="PASS" for r in verify(p,plan)) else "invalid"
        return "valid" if session.evaluate(p,plan).accepted else "invalid"
    t=time.perf_counter_ns();result=run();elapsed=(time.perf_counter_ns()-t)/1e6
    assert result==("valid" if gates<=1024 or route.endswith("verify") else "partial"),(route,gates,result)
    return {"width":n,"gates":gates,"route":route,"start_rss_kib":start,"build_rss_kib":build,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"elapsed_ms":elapsed}

def main():
    if len(sys.argv)>1:
        print(json.dumps(worker(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3])));return
    count=parity();rows=[];rng=random.Random(729)
    for n in (64,1024):
        p,plan=fixture(n,1024,2);s=VerificationSession()
        def legacy():return check_report(p,plan,make_report(p,plan))
        def candidate():return s.evaluate(p,plan,evidence=True)
        for f in (legacy,candidate):f()
        samples={"legacy":[],"session":[]}
        for _ in range(7):
            methods=[("legacy",legacy),("session",candidate)];rng.shuffle(methods)
            for key,f in methods:
                t=time.perf_counter_ns();f();samples[key].append((time.perf_counter_ns()-t)/1000)
        rows.append({"width":n,"gates":1024,"median_us":{k:statistics.median(v) for k,v in samples.items()},"samples_us":samples})
    mem=[]
    for n in (64,1024):
        for g,routes in ((1024,("legacy","session")),(100000,("legacy-verify","session-verify"))):
            for route in routes:
                for _ in range(3):
                    mem.append(json.loads(subprocess.check_output([sys.executable,"-I",__file__,str(n),str(g),route],text=True,timeout=120)))
    print(json.dumps({"scope":"shared CI, process RSS includes imports and circuit build; evidence at 1024 gates, verification at 100k; no native benchmark","parity_and_identity_controls":count,"timings":rows,"rss":mem},indent=2))
if __name__=="__main__":main()

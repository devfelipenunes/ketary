"""Research-only evidence pipeline decomposition on the frozen candidate."""
import argparse,cProfile,gc,hashlib,json,math,os,platform,random,resource,statistics,sys,time,tracemalloc
from pathlib import Path
from qcontract_v0_preview import Circuit,Observable,transition,verify
from qcontract_v0_preview.contracts import ContractIR
from qcontract_v0_preview.models import canonical,unique_object
from qcontract_v0_preview.portable_clifford import produce,replay
from qcontract_v0_preview.portable_report import _report_from_verdicts,check_report
from qcontract_v0_preview.next_session import VerificationSession
from qcontract_v0_preview.wide_clifford import image
from qcontract_v0_preview._next_composition import CompositionSession,linear
SHA="fa61c323c3edf76599324abb2fb8226c601ac120d10c3145492f8c53ddf30dbe"
def measure(fn):
    t=time.perf_counter_ns();v=fn();return v,time.perf_counter_ns()-t
def stats(xs):
    s=sorted(xs);return dict(p50_ns=statistics.median(s),p95_ns=s[math.ceil(.95*len(s))-1],raw_ns=xs)
def profile(fn):
    pr=cProfile.Profile();pr.enable()
    try:v=fn()
    finally:pr.disable()
    rows=[]
    for x in pr.getstats():
        code=x.code
        name=code if isinstance(code,str) else f"{Path(code.co_filename).name}:{code.co_firstlineno}:{code.co_name}"
        rows.append(dict(name=name,calls=x.callcount,recursive=x.reccallcount,self_seconds=x.inlinetime,cumulative_seconds=x.totaltime))
    return v,sorted(rows,key=lambda x:x["self_seconds"],reverse=True)[:30]
def memory(fn):
    gc.collect();tracemalloc.start()
    try:
        v=fn();current,peak=tracemalloc.get_traced_memory()
        return v,dict(retained_python_bytes=current,peak_python_bytes=peak)
    finally:tracemalloc.stop()
def main():
    ap=argparse.ArgumentParser();ap.add_argument("wheel");ap.add_argument("--width",type=int,required=True)
    ap.add_argument("--gates",type=int,required=True);ap.add_argument("--samples",type=int,default=5)
    ap.add_argument("--seed",type=int,default=61827);ap.add_argument("--soak",type=int,default=24)
    a=ap.parse_args()
    assert hashlib.sha256(Path(a.wheel).read_bytes()).hexdigest()==SHA
    assert sys.version_info[:2]==(3,12) and 2<=a.width<=1024 and 1<=a.gates<=1024 and a.samples>=5 and a.soak>=24
    rng=random.Random(a.seed);n=a.width;c=Circuit(n)
    for _ in range(a.gates):
        g=rng.choice(("h","s","sdg","x","z","cx"));i=rng.randrange(n)
        wires=(i,(i+1+rng.randrange(n-1))%n) if g=="cx" else (i,)
        c.append(g,*wires)
    p=c.snapshot();obs=[Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2)) for _ in range(8)]
    claims=[]
    for i,o in enumerate(obs):
        before=image(p,o).image
        if i%2:before=Observable(n,before.x,before.z,before.sign^1)
        claims.append(transition(f"claim-{i}",before=before,after=o))
    batches=[]
    for k in (1,8):
        plan=ContractIR(n,tuple(claims[:k]));want=tuple("FAIL" if i%2 else "PASS" for i in range(k))
        verdicts=verify(p,plan);assert tuple(x.status for x in verdicts)==want
        raw=_report_from_verdicts(p,plan,verdicts);obj=json.loads(raw,object_pairs_hook=unique_object)
        checked=check_report(p,plan,raw);assert checked.status=="valid" and tuple(x.verdict for x in checked.rows)==want
        leaf=claims[0];cert=produce(p,leaf);assert replay(p,leaf,cert).status=="valid"
        sess=VerificationSession();sess.evaluate(p,plan)
        funcs={"verify":lambda:verify(p,plan),"report_production":lambda:_report_from_verdicts(p,plan,verdicts),
               "report_replay":lambda:check_report(p,plan,raw),
               "session_full":lambda:sess.evaluate(p,plan,evidence=True),
               "report_json_encode":lambda:canonical(obj),"report_json_decode":lambda:json.loads(raw,object_pairs_hook=unique_object),
               "program_digest":lambda:p.digest,"contract_digest":lambda:plan.digest,
               "single_certificate_production":lambda:produce(p,leaf),"single_certificate_replay":lambda:replay(p,leaf,cert)}
        def check(route,v):
            if route=="verify":assert tuple(x.status for x in v)==want
            elif route in ("report_production","report_json_encode"):assert v==raw
            elif route=="report_replay":assert v==checked
            elif route=="session_full":assert v.portable_evidence_complete and v.wide_evidence==raw and tuple(x.verdict for x in v.rows)==want
            elif route=="report_json_decode":assert v==obj
            elif route=="program_digest":assert v==p.digest
            elif route=="contract_digest":assert v==plan.digest
            elif route=="single_certificate_production":assert v==cert
            elif route=="single_certificate_replay":assert v.status=="valid" and v.verdict=="PASS" and v.checked_steps==a.gates
        rec=[]
        for _ in range(a.samples):
            order=list(funcs);rng.shuffle(order);row={"order":order}
            for route in order:
                v,dt=measure(funcs[route]);check(route,v);row[route]=dt
            rec.append(row)
        profiles={};mem={}
        for route in ("report_production","report_replay","session_full"):
            v,profile_rows=profile(funcs[route]);check(route,v);profiles[route]=profile_rows
            v,m=memory(funcs[route]);check(route,v);mem[route]=m
        # Adversarial report controls. Recomputed canonical bytes do not restore semantic validity.
        mutated=json.loads(raw);mutated["rows"][0]["status"]="FAIL"
        assert check_report(p,plan,canonical(mutated)).status=="invalid"
        mutated=json.loads(raw);mutated["rows"][0]["evidence"]["trace"][0][2]^=1
        assert check_report(p,plan,canonical(mutated)).status=="invalid"
        assert check_report(p,plan,raw+b"\n").status=="invalid"
        if a.gates>1:assert check_report(p,plan,raw,max_work=1).status=="partial"
        batches.append(dict(claims=k,bytes=len(raw),verdicts=list(want),timing={route:stats([r[route] for r in rec]) for route in funcs},
            records=rec,profiles=profiles,python_memory=mem,adversarial_controls=4))
    # Exact-byte reuse via the existing composition session, single leaf avoids artificial boundary mismatch.
    leaf=claims[0];cert=produce(p,leaf);leaves=((p,leaf,cert),);cache=CompositionSession(cap=2)
    assert linear(leaves).status=="valid"
    cold=cache.check(leaves);assert cold.status=="valid" and cold.hits==0 and cold.replayed_steps==a.gates
    warm=cache.check(leaves);assert warm.status=="valid" and warm.hits==1 and warm.replayed_steps==0 and warm.logical_steps==a.gates
    assert cache.check(leaves,max_work=a.gates-1).status=="exhausted"
    assert cache.check(((p,leaf,cert+b"\n"),)).status=="invalid"
    assert CompositionSession().check(leaves).hits==0
    cache.clear();assert cache.check(leaves).hits==0
    timings={"linear":[],"warm_cache":[]}
    for _ in range(a.samples):
        for route,fn in (("linear",lambda:linear(leaves)),("warm_cache",lambda:cache.check(leaves))):
            v,dt=measure(fn);assert v.status=="valid";timings[route].append(dt)
    # Short repeated-use diagnostic, not a long soak or a leak proof.
    gc.collect();tracemalloc.start();start=tracemalloc.get_traced_memory()[0]
    points=[]
    for j in range(a.soak):
        v=cache.check(leaves);assert v.status=="valid" and v.hits==1
        if j%8==7:gc.collect();points.append(dict(iteration=j+1,current_python_bytes=tracemalloc.get_traced_memory()[0]))
    current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    print(json.dumps(dict(status="passed",width=n,gates=a.gates,python=sys.version,platform=platform.platform(),
        affinity=sorted(os.sched_getaffinity(0)),rss_highwater_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        batches=batches,cache=dict(controls=7,timing={k:stats(v) for k,v in timings.items()},logical_steps=warm.logical_steps,
        replayed_steps=warm.replayed_steps,soak_iterations=a.soak,retained_delta_python_bytes=current-start,peak_python_bytes=peak,points=points),
        scope="Shared CI diagnostic. cProfile perturbation; cumulative times overlap. tracemalloc excludes native allocations and process RSS is aggregate. No new cache or runtime changes, no long soak or dedicated benchmark."),indent=2))
if __name__=="__main__":main()

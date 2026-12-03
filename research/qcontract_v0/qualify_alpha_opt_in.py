"""Installed opt-in integrations; exact #815 binary comparator, legacy JSON.
No root exports changed. Shared CI timing diagnostic only.
"""
import json, pathlib, random, statistics, sys, threading, time
from qcontract.models import ProgramIR, Observable, Operation, canonical
from qcontract.contracts import Claim
from qcontract.portable_clifford import produce, replay, MAX_TRACE, MAX_BYTES
from qcontract.wide_clifford import image
from qcontract.experimental_binary import produce_binary, replay_binary
from qcontract.experimental_replay_pool import ReplayPool, ReplayRequest, ReplayCancelled

def make(n,d,rng,fail=False):
    g=("h","s","sdg","x","z","cx") if n>1 else ("h","s","sdg","x","z")
    p=ProgramIR(n,tuple(Operation(k,tuple(rng.sample(range(n),2 if k=="cx" else 1))) for k in (rng.choice(g) for _ in range(d))))
    a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2));b=image(p,a).image
    c=Claim('alpha"\\probe',"transition",a,Observable(n,b.x,b.z,b.sign^int(fail)))
    return p,c

def rejected(fn,typ):
    try:fn()
    except typ:return 1
    raise AssertionError("expected rejection")

def main():
    refdir,out=map(pathlib.Path,sys.argv[1:])
    sys.path.insert(0,str(refdir.resolve()))
    from direct_binary import pack, replay_direct
    rng=random.Random(8162026);controls=0;rows=[];requests=[]
    for n,d in ((1,0),(1,1),(7,31),(8,100),(65,225),(129,1000),(1024,4096)):
        for fail in (False,True):
            p,c=make(n,d,rng,fail);raw=produce(p,c);blob=produce_binary(p,c)
            assert blob==pack(p,c,raw)
            expected=replay(p,c,raw)
            assert replay_binary(p,c,blob)==replay_direct(p,c,blob)==expected
            controls+=2
            assert replay(p,c,blob).status=="invalid" and replay_binary(p,c,raw).status=="invalid";controls+=2
            for _ in range(64):
                pos=rng.randrange(len(blob));bad=blob[:pos]+bytes([blob[pos]^(1<<rng.randrange(8))])+blob[pos+1:]
                assert replay_binary(p,c,bad).status=="invalid";controls+=1
            for bad in (blob+b" ",blob[:-1],b"X"+blob[1:]):
                assert replay_binary(p,c,bad).status=="invalid";controls+=1
            if d>1:
                assert produce_binary(p,c,max_work=d-1) is None and replay_binary(p,c,blob,max_work=d-1).status=="exhausted";controls+=2
            wrong=Claim("other","transition",c.after,c.before)
            assert replay_binary(p,wrong,blob).status=="invalid";controls+=1
            routes={"json":lambda:replay(p,c,produce(p,c)),"binary":lambda:replay_binary(p,c,produce_binary(p,c))}
            samples={k:[] for k in routes}
            for f in routes.values():assert f()==expected
            for _ in range(7):
                order=list(routes);rng.shuffle(order)
                for k in order:
                    t=time.perf_counter_ns();assert routes[k]()==expected;samples[k].append(time.perf_counter_ns()-t)
            rows.append({"width":n,"gates":d,"verdict":expected.verdict,"json_bytes":len(raw),"binary_bytes":len(blob),"samples_ns":samples,"median_ns":{k:statistics.median(v) for k,v in samples.items()}})
    for i in range(32):
        p,c=make(64,1000,rng,bool(i%2));enc="binary" if i%2 else "json"
        raw=(produce_binary if enc=="binary" else produce)(p,c)
        requests.append(ReplayRequest(p,c,raw if i%5 else raw+b" ",enc))
    requests=tuple(requests)
    expected=tuple((replay if r.encoding=="json" else replay_binary)(r.program,r.claim,r.evidence) for r in requests)
    event=threading.Event()
    pool=ReplayPool(mode="auto",max_workers=4)
    controls+=rejected(lambda:pool.verify_many(requests),RuntimeError)
    with pool:
        a=pool.verify_many(requests[:1]);assert a.route=="serial" and a.results==expected[:1] and a.peak_pending==0;controls+=1
        a=pool.verify_many(requests);assert a.route=="serial" and a.results==expected and pool._pool is None;controls+=1
        observed=pool.prepare();assert 1<=observed<=4;controls+=1
        a=pool.verify_many(requests);assert a.route==("process" if observed>=2 else "serial") and a.results==expected and a.peak_pending<=8;controls+=1
        event.set();controls+=rejected(lambda:pool.verify_many(requests,cancel=event),ReplayCancelled)
        event.clear();assert pool.verify_many(requests[:1]).results==expected[:1];controls+=1
        controls+=rejected(lambda:pool.verify_many(requests*32),ValueError)
        controls+=rejected(lambda:pool.verify_many(requests,cancel=True),TypeError)
        wrong_thread=[]
        def other_thread():
            try:pool.verify_many(requests[:1])
            except RuntimeError:wrong_thread.append(True)
        th=threading.Thread(target=other_thread);th.start();th.join()
        assert wrong_thread==[True];controls+=1
    with ReplayPool(mode="process",max_workers=4) as pool:
        assert pool.verify_many(requests).results==expected;controls+=1
        # Simulate a broken process using only the private test-owned executor.
        import os
        from concurrent.futures.process import BrokenProcessPool
        try:pool._pool.submit(os._exit,7).result(timeout=30)
        except BrokenProcessPool:controls+=1
        else:raise AssertionError("worker crash not observed")
        controls+=rejected(lambda:pool.verify_many(requests),BrokenProcessPool)
        controls+=rejected(lambda:pool.verify_many(requests[:1]),RuntimeError)
    controls+=rejected(lambda:pool.verify_many(requests[:1]),RuntimeError)
    with ReplayPool() as s,ReplayPool(mode="process",max_workers=4) as p:
        assert s.verify_many(requests).results==p.verify_many(requests).results==expected;controls+=1
        times={"serial":[],"process":[]}
        for _ in range(5):
            order=list(times);rng.shuffle(order)
            for route in order:
                t=time.perf_counter_ns();assert (s if route=="serial" else p).verify_many(requests).results==expected
                times[route].append(time.perf_counter_ns()-t)
    controls+=rejected(lambda:ReplayRequest(requests[0].program,requests[0].claim,b"x"*(MAX_BYTES+1)),ValueError)
    controls+=rejected(lambda:ReplayPool(max_workers=True),ValueError)
    report={"scope":"opt-in installed Alpha candidate; same #815 binary bytes and legacy JSON outcomes, paired diagnostics; no active kill or public stable format","controls":controls,"binary_rows":rows,"pool_samples_ns":times,"auto_policy":"explicit prepare with >=2 observed workers; >=32 plausible requests and 32000 gate visits; heuristic not validation"}
    out.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print({"controls":controls,"binary_rows":len(rows)})
if __name__=="__main__":main()

"""Held-out qualification of prepared auto selection, not a universal timing guarantee."""
import json,pathlib,random,statistics,sys,threading,time
from qcontract.models import ProgramIR,Observable,Operation
from qcontract.contracts import Claim
from qcontract.wide_clifford import image
from qcontract.portable_clifford import produce
from qcontract.experimental_binary import produce_binary
from qcontract.experimental_replay_pool import ReplayPool,ReplayRequest,ReplayCancelled

def make(n,d,count,kind,rng):
    out=[]
    for i in range(count):
        p=ProgramIR(n,tuple(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))) for g in (rng.choice(("h","s","sdg","x","z","cx")) for _ in range(d))))
        a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),0);b=image(p,a).image
        c=Claim("heldout"+str(i),"transition",a,Observable(n,b.x,b.z,b.sign^(i%2)))
        enc="binary" if kind=="binary" or kind=="mixed" and i%2 else "json"
        raw=(produce_binary if enc=="binary" else produce)(p,c)
        if kind=="short":raw=b"bad"
        out.append(ReplayRequest(p,c,raw,enc,max_work=d-1 if kind=="exhausted" else 2_000_000))
    return tuple(out)

def main():
    rng=random.Random(8192027);rows=[];checks=0
    cells=((9,120,64,"mixed"),(65,1001,31,"mixed"),(65,1001,32,"mixed"),
           (65,1001,33,"mixed"),(65,1001,32,"short"),(65,1001,32,"exhausted"),
           (129,1500,24,"binary"),(129,1500,48,"binary"),(1024,4096,4,"json"))
    for n,d,count,kind in cells:
        req=make(n,d,count,kind,rng)
        with ReplayPool() as serial,ReplayPool(mode="process",max_workers=4) as process,ReplayPool(mode="auto",max_workers=4) as auto:
            expected=serial.verify_many(req).results
            t=time.perf_counter_ns();cold=auto.verify_many(req);cold_ns=time.perf_counter_ns()-t
            assert cold.route=="serial" and cold.results==expected and auto._pool is None;checks+=1
            t=time.perf_counter_ns();workers=auto.prepare();prepare_ns=time.perf_counter_ns()-t
            assert 1<=workers<=4;checks+=1
            a=auto.verify_many(req);want="process" if workers>=2 and count>=32 and count*d>=32000 and kind not in ("short","exhausted") else "serial"
            assert a.route==want and a.results==expected and a.peak_pending<=8;checks+=1
            assert process.verify_many(req).results==expected;checks+=1
            pools={"serial":serial,"process":process,"auto":auto};samples={k:[] for k in pools}
            for _ in range(5):
                order=list(pools);rng.shuffle(order)
                for k in order:
                    t=time.perf_counter_ns();v=pools[k].verify_many(req);samples[k].append(time.perf_counter_ns()-t)
                    assert v.results==expected;checks+=1
            rows.append({"width":n,"gates":d,"count":count,"kind":kind,"observed_workers":workers,"cold_auto_ns":cold_ns,"prepare_ns":prepare_ns,"route":a.route,"samples_ns":samples,"median_ns":{k:statistics.median(v) for k,v in samples.items()}})
    # Deterministic cancellation after actual submission, not an active process kill.
    req=make(65,1001,32,"mixed",rng)
    with ReplayPool(mode="process",max_workers=4) as p:
        p.prepare();event=threading.Event();submit=p._pool.submit
        def submit_then_cancel(*args,**kwargs):
            f=submit(*args,**kwargs);event.set();return f
        p._pool.submit=submit_then_cancel
        try:p.verify_many(req,cancel=event)
        except ReplayCancelled:checks+=1
        else:raise AssertionError("partial batch returned")
        assert p._pool is None;checks+=1
        try:p.verify_many(req)
        except RuntimeError:checks+=1
        else:raise AssertionError("cancelled context reused")
    pathlib.Path(sys.argv[1]).write_text(json.dumps({"scope":"installed Python 3.12; new seed; no timing gate; prepare cost separately measured; no active kill","seed":8192027,"checks":checks,"rows":rows},indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()

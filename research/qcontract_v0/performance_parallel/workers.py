"""Bounded persistent process diagnostics, not a runtime API."""
import concurrent.futures as cf, multiprocessing as mp, random, time, json, pathlib, sys, statistics
from qcontract.models import ProgramIR, Operation, Observable
from qcontract.contracts import Claim
from qcontract.wide_clifford import image
from qcontract.portable_clifford import produce,replay
def task(v):
    p,c,raw=v
    r=replay(p,c,raw);return r.status,r.verdict,r.checked_steps
def failure():
    raise RuntimeError("intentional worker exception")
def block(event):
    if not event.wait(20):raise TimeoutError("test gate")
    return "released"
def main():
    rng=random.Random(81106);payloads=[]
    for i in range(32):
        n,d=(64,1000) if i%2 else (256,512)
        p=ProgramIR(n,tuple(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))) for g in (rng.choice(("h","s","sdg","x","z","cx")) for _ in range(d))))
        a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),0);b=image(p,a).image
        c=Claim("job"+str(i),"transition",a,Observable(n,b.x,b.z,b.sign^(i%2)));raw=produce(p,c)
        payloads.append((p,c,raw if i%5 else raw+b" "))
    expected=list(map(task,payloads));rows=[];ctx=mp.get_context("spawn")
    for w in (1,2,4,8,16):
        with cf.ProcessPoolExecutor(max_workers=w,mp_context=ctx) as pool:
            t=time.perf_counter_ns();assert list(pool.map(task,payloads))==expected;startup=time.perf_counter_ns()-t
            try:pool.submit(failure).result(timeout=30)
            except RuntimeError as e:assert str(e)=="intentional worker exception"
            else:raise AssertionError("expected failure")
            assert pool.submit(task,payloads[0]).result(timeout=30)==expected[0]
            samples={"serial":[],"persistent":[]}
            for rep in range(7):
                for k in (("serial","persistent") if rep%2 else ("persistent","serial")):
                    t=time.perf_counter_ns();v=list(map(task,payloads)) if k=="serial" else list(pool.map(task,payloads));samples[k].append(time.perf_counter_ns()-t)
                    assert v==expected
            rows.append({"workers":w,"cold_ns":startup,"samples_ns":samples,"median_ns":{k:statistics.median(v) for k,v in samples.items()}})
    # Guaranteed queued cancellation with one occupied thread (not process kill).
    with cf.ThreadPoolExecutor(max_workers=1) as pool:
        import threading
        gate=threading.Event()
        running=pool.submit(block,gate)
        try:
            queued=pool.submit(task,payloads[0]);assert queued.cancel() and queued.cancelled()
        finally:gate.set()
        assert running.result(timeout=30)=="released"
    pathlib.Path(sys.argv[1]).write_text(json.dumps({"scope":"spawn persistent processes; matched 32 distinct requests including invalid; worker exception recovery; queued cancellation thread-only, no claim of process cancellation","rows":rows,"controls":6},indent=2)+"\n")
if __name__=="__main__":main()

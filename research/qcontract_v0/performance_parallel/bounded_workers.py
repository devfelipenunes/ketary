"""Research-only bounded dispatch. Trusted local immutable payloads.
No public executor, hard kill, timeout guarantee or changed verifier limits.
"""
import concurrent.futures as cf, multiprocessing as mp, random, sys, pathlib, time, statistics,json
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from workers import task
from qcontract.models import ProgramIR,Operation,Observable
from qcontract.contracts import Claim
from qcontract.wide_clifford import image
from qcontract.portable_clifford import produce,replay,MAX_BYTES

def bounded(pool,payloads,limit,*,stop_after=None,submitter=task):
    if type(limit) is not int or not 1<=limit<=32:raise ValueError("pending cap")
    if type(payloads) is not tuple or not 1<=len(payloads)<=1000:raise ValueError("request cap")
    if any(type(raw) is not bytes or len(raw)>MAX_BYTES for _,_,raw in payloads):raise ValueError("bytes")
    if sum(len(raw) for _,_,raw in payloads)>32_000_000 or sum(max(1,len(p.operations)) for p,_,_ in payloads)>2_000_000:raise ValueError("aggregate cap")
    if stop_after is not None and (type(stop_after) is not int or not 0<=stop_after<=len(payloads)):raise ValueError("stop count")
    # stop_after is a deterministic admission-stop test, not an interrupt of active work.
    admitted=len(payloads) if stop_after is None else stop_after
    pending={};results=[None]*admitted;next_index=0;peak=0
    try:
        while next_index<admitted or pending:
            while next_index<admitted and len(pending)<limit:
                f=pool.submit(submitter,payloads[next_index]);pending[f]=next_index;next_index+=1
                peak=max(peak,len(pending))
            if not pending:break
            done,_=cf.wait(tuple(pending),return_when=cf.FIRST_COMPLETED)
            for f in done:results[pending.pop(f)]=f.result()
        return tuple(results),peak,next_index
    except BaseException:
        # Futures already running cannot be cancelled by this API.
        for f in pending:f.cancel()
        raise

def fail_task(payload):
    raise RuntimeError("intentional dispatch failure")

def main():
    rng=random.Random(81306);jobs=[]
    for i in range(32):
        n=64;d=1000
        p=ProgramIR(n,tuple(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))) for g in (rng.choice(("h","s","sdg","x","z","cx")) for _ in range(d))))
        a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),i%2);b=image(p,a).image
        c=Claim("job"+str(i),"transition",a,Observable(n,b.x,b.z,b.sign^(i%2)));raw=produce(p,c)
        jobs.append((p,c,raw if i%5 else raw+b" "))
    rows=[];controls=0
    for w in (1,2,4,8):
        with cf.ProcessPoolExecutor(max_workers=w,mp_context=mp.get_context("spawn")) as pool:
            for payloads in (tuple(jobs),tuple(jobs)*4):
                expected=tuple(map(task,payloads));limit=2*w
                got,peak,submitted=bounded(pool,payloads,limit)
                assert got==expected and peak<=limit and submitted==len(payloads);controls+=1
                timings={"serial":[],"map":[],"bounded":[]}
                for rep in range(5):
                    order=list(timings);rng.shuffle(order)
                    for mode in order:
                        t=time.perf_counter_ns()
                        if mode=="serial":actual=tuple(map(task,payloads))
                        elif mode=="map":actual=tuple(pool.map(task,payloads))
                        else:
                            actual,high,count=bounded(pool,payloads,limit)
                            assert high<=limit and count==len(payloads)
                        timings[mode].append(time.perf_counter_ns()-t);assert actual==expected
                rows.append({"workers":w,"requests":len(payloads),"limit":limit,"peak_pending":peak,"samples_ns":timings,"medians_ns":{k:statistics.median(v) for k,v in timings.items()}})
            payloads=tuple(jobs)
            for stop in (0,3,17):
                got,peak,count=bounded(pool,payloads,2*w,stop_after=stop)
                assert count==stop and got==tuple(map(task,payloads[:stop]));controls+=1
            try:bounded(pool,payloads,2*w,submitter=fail_task)
            except RuntimeError as e:assert str(e)=="intentional dispatch failure";controls+=1
            else:raise AssertionError("missing failure")
            assert pool.submit(task,payloads[0]).result(timeout=30)==task(payloads[0]);controls+=1
            for invalid,lim in ((payloads,0),(payloads,33),(payloads*32,2),(((payloads[0][0],payloads[0][1],b"x"*(MAX_BYTES+1)),),2)):
                try:bounded(pool,invalid,lim)
                except ValueError:controls+=1
                else:raise AssertionError("cap not enforced")
    pathlib.Path(sys.argv[1]).write_text(json.dumps({"scope":"research-only; persistent spawn processes; max pending futures bounded; stop admission only, no active process cancellation; shared CI","controls":controls,"rows":rows},indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()

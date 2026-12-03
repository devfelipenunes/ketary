"""Research-only memory, binary bridge and persistent worker diagnostics.
No public codec, new runtime API or relaxed Alpha admission.
"""
import concurrent.futures as cf
import hashlib,json,pathlib,random,statistics,struct,sys,time,tracemalloc,os
from qcontract.models import Observable, Operation, ProgramIR, canonical
from qcontract.contracts import Claim
from qcontract.wide_clifford import image
from qcontract.portable_clifford import produce,replay,MAX_BYTES,MAX_TRACE
MAGIC=b"QCBP\x01"
ENCODER=json.JSONEncoder(sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def stream_equal(obj,raw):
    pos=0
    for part in ENCODER.iterencode(obj):
        b=part.encode("ascii")
        if not raw.startswith(b,pos):return False
        pos+=len(b)
    return pos==len(raw)
def pack(raw,n):
    if type(raw) is not bytes or len(raw)>MAX_BYTES:raise ValueError("cap")
    obj=json.loads(raw)
    if canonical(obj)!=raw:raise ValueError("canonical")
    rows=obj.pop("trace");meta=canonical(obj);size=(n+7)//8
    if len(rows)>MAX_TRACE or len(meta)>MAX_BYTES:raise ValueError("cap")
    payload=b"".join(x.to_bytes(size,"little")+z.to_bytes(size,"little")+bytes([s]) for x,z,s in rows)
    result=MAGIC+struct.pack(">II",len(meta),len(rows))+meta+payload
    if len(result)>MAX_BYTES:raise ValueError("cap")
    return result
def unpack(blob,n,expected_count):
    if type(blob) is not bytes or not len(MAGIC)+8<=len(blob)<=MAX_BYTES or not blob.startswith(MAGIC):raise ValueError("header")
    ml,count=struct.unpack_from(">II",blob,len(MAGIC));start=len(MAGIC)+8;size=(n+7)//8;stride=2*size+1
    if count!=expected_count or count>MAX_TRACE or ml==0 or start+ml+stride*count!=len(blob):raise ValueError("length")
    meta=blob[start:start+ml];obj=json.loads(meta)
    if type(obj) is not dict or set(obj)!={"schema","program_digest","claim","width","verdict"} or canonical(obj)!=meta:raise ValueError("metadata")
    rows=[]
    for i in range(start+ml,len(blob),stride):
        x=int.from_bytes(blob[i:i+size],"little");z=int.from_bytes(blob[i+size:i+2*size],"little");s=blob[i+2*size]
        if max(x,z).bit_length()>n or s>1:raise ValueError("row")
        rows.append([x,z,s])
    obj["trace"]=rows;raw=canonical(obj)
    if len(raw)>MAX_BYTES:raise ValueError("decoded cap")
    return raw
def verify_binary(p,c,b):
    try:return replay(p,c,unpack(b,p.width,len(p.operations)))
    except (ValueError,TypeError,OverflowError,RecursionError,UnicodeError):return None
def timed(routes,rng,reps=5):
    values={k:[] for k in routes}
    for f in routes.values():f()
    for _ in range(reps):
        keys=list(routes);rng.shuffle(keys)
        for k in keys:
            t=time.perf_counter_ns();routes[k]();values[k].append(time.perf_counter_ns()-t)
    return {k:{"samples_ns":v,"median_ns":statistics.median(v)} for k,v in values.items()}
def peak(f):
    tracemalloc.start()
    try:f();return tracemalloc.get_traced_memory()[1]
    finally:tracemalloc.stop()
def task(v):
    p,c,raw=v;r=replay(p,c,raw);return (r.status,r.verdict,r.checked_steps)
def make(rng,n,d):
    return ProgramIR(n,tuple(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))) for g in [rng.choice(("h","s","sdg","x","z","cx")) for _ in range(d)]))
def main():
    rng=random.Random(91008);rows=[];controls=0;parallel=[];jobs=[]
    for n,d in ((8,100),(64,1000),(129,1000),(256,1000),(1024,4096)):
        p=make(rng,n,d);a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),0)
        b=image(p,a).image
        for fail in (False,True):
            target=Observable(n,b.x,b.z,b.sign^int(fail))
            c=Claim("probe","transition",a,target);raw=produce(p,c);obj=json.loads(raw);blob=pack(raw,n)
            assert unpack(blob,n,d)==raw and verify_binary(p,c,blob)==replay(p,c,raw)
            assert stream_equal(obj,raw) and not stream_equal(obj,raw+b" ")
            for bad in (blob[:-1],blob+b"\0",b"X"+blob[1:],blob[:5]+b"\xff"*4+blob[9:],blob[:-1]+bytes([2]),blob[:-1]+bytes([blob[-1]^1])):
                result=verify_binary(p,c,bad);assert result is None or result.status!="valid";controls+=1
            wrong=Claim("other","transition",a,target)
            assert verify_binary(p,wrong,blob).status=="invalid";controls+=1
            fs={"canonical_equal":lambda:canonical(obj)==raw,"stream_equal":lambda:stream_equal(obj,raw),"json_replay":lambda:replay(p,c,raw),"binary_bridge_replay":lambda:verify_binary(p,c,blob),"pack":lambda:pack(raw,n)}
            rows.append({"width":n,"gates":d,"verdict":"FAIL" if fail else "PASS","json_bytes":len(raw),"binary_bytes":len(blob),"timings":timed(fs,rng),"python_peak_bytes":{k:peak(f) for k,f in fs.items()}})
    # Distinct programs/claims, alternating PASS and FAIL and invalid controls.
    for i in range(32):
        p=make(rng,64,1000);a=Observable(64,rng.getrandbits(64),rng.getrandbits(64),i%2);b=image(p,a).image
        c=Claim("job"+str(i),"transition",a,Observable(64,b.x,b.z,b.sign^(i%2)));raw=produce(p,c)
        jobs.append((p,c,raw if i%5 else raw+b" "))
    expected=list(map(task,jobs))
    for workers in (1,2,4,8,16):
        fs={"serial":lambda:list(map(task,jobs))}
        with cf.ThreadPoolExecutor(max_workers=workers) as threads,cf.ProcessPoolExecutor(max_workers=workers) as processes:
            fs.update({"threads":lambda:list(threads.map(task,jobs)),"processes":lambda:list(processes.map(task,jobs))})
            for f in fs.values():assert f()==expected
            times=timed(fs,rng)
            for f in fs.values():assert f()==expected
            parallel.append({"workers":workers,"requests":len(jobs),"timings":times})
    report={"scope":"Installed Alpha Python 3.12 diagnostic; binary bridge restores canonical v1 before unchanged replay. Not admitted codec; peak excludes pre-existing object/bytes; warmed pools exclude startup; shared runners.",
            "parent":"91da0bb50333eaa9d1a696fa2e04fbcf153032c9","python":sys.version,"cpus":os.cpu_count(),"controls":controls,"rows":rows,"parallel":parallel}
    pathlib.Path(sys.argv[1]).write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print({"controls":controls,"rows":len(rows),"worker_configurations":len(parallel)})
if __name__=="__main__":main()

"""Experimental fixed-width binary trace, isolated from Alpha runtime.
No public evidence format. Header, canonical identity, exact independent replay."""
import json,struct,random,time,statistics,tracemalloc,pathlib,sys,hashlib
from qcontract.models import Observable, Operation, ProgramIR, canonical, unique_object
from qcontract.portable_clifford import (MAX_BYTES,MAX_TRACE,Replay,identity,independent_step,validate_inputs,produce,replay)
from qcontract.contracts import Claim
from qcontract.wide_clifford import image
MAGIC=b"QCBD\x01"
HEADER=struct.Struct(">II")

def pack(program,claim,raw):
    if type(raw) is not bytes or len(raw)>MAX_BYTES:raise ValueError("input cap")
    obj=json.loads(raw,object_pairs_hook=unique_object)
    if type(obj) is not dict or canonical(obj)!=raw:raise ValueError("canonical")
    trace=obj.pop("trace");meta=canonical(obj);size=(program.width+7)//8
    if type(trace) is not list or len(trace)!=len(program.operations) or len(trace)>MAX_TRACE:raise ValueError("trace length")
    if obj.get("verdict") not in ("PASS","FAIL") or meta!=canonical({**identity(program,claim),"verdict":obj["verdict"]}):raise ValueError("identity")
    buf=bytearray(MAGIC+HEADER.pack(len(meta),len(trace))+meta)
    for row in trace:
        if type(row) is not list or len(row)!=3:raise ValueError("row")
        o=Observable(program.width,*row)
        buf.extend(o.x.to_bytes(size,"little"));buf.extend(o.z.to_bytes(size,"little"));buf.append(o.sign)
    if len(buf)>MAX_BYTES:raise ValueError("cap")
    return bytes(buf)

def replay_direct(program,claim,blob,*,max_work=2_000_000):
    validate_inputs(program,claim,max_work)
    invalid=Replay("invalid")
    if type(blob) is not bytes or not len(MAGIC)+HEADER.size<=len(blob)<=MAX_BYTES:return invalid
    if len(program.operations)>MAX_TRACE or any(o.gate in ("t","tdg") for o in program.operations):return Replay("unavailable")
    if not blob.startswith(MAGIC):return invalid
    ml,count=HEADER.unpack_from(blob,len(MAGIC));start=len(MAGIC)+HEADER.size;size=(program.width+7)//8;stride=2*size+1
    if count!=len(program.operations) or ml==0 or start+ml+stride*count!=len(blob):return invalid
    ident=identity(program,claim);meta=blob[start:start+ml]
    if meta==canonical({**ident,"verdict":"PASS"}):verdict="PASS"
    elif meta==canonical({**ident,"verdict":"FAIL"}):verdict="FAIL"
    else:return invalid
    if count>max_work:return Replay("exhausted")
    view=memoryview(blob);current=claim.after;pos=start+ml;checked=0
    for op in reversed(program.operations):
        x=int.from_bytes(view[pos:pos+size],"little");z=int.from_bytes(view[pos+size:pos+2*size],"little");s=view[pos+2*size];pos+=stride
        if max(x,z).bit_length()>program.width or s>1:return invalid
        got=Observable(program.width,x,z,s)
        if independent_step(current,op)!=got:return Replay("invalid",checked_steps=checked)
        current=got;checked+=1
    if ("PASS" if current==claim.before else "FAIL")!=verdict:return Replay("invalid",checked_steps=checked)
    return Replay("valid",verdict,checked)

def case(n,d,seed,fail):
    rng=random.Random(seed)
    p=ProgramIR(n,tuple(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))) for g in (rng.choice(("h","s","sdg","x","z","cx")) for _ in range(d))))
    a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),seed%2);b=image(p,a).image
    c=Claim("direct","transition",a,Observable(n,b.x,b.z,b.sign^int(fail)))
    return p,c,produce(p,c)

def rss_child(mode,n,d,seed):
    import resource
    p,c,raw=case(n,d,seed,False)
    blob=pack(p,c,raw)
    baseline=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    r=replay(p,c,raw) if mode=="json" else replay_direct(p,c,blob)
    assert r.status=="valid"
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps({"mode":mode,"baseline_high_water":baseline,"peak_high_water":peak,"unit":"bytes" if sys.platform=="darwin" else "KiB","scope":"both prepared representations retained, process high-water, not incremental live RSS"}))

def main():
    import subprocess
    rng=random.Random(8112026);rows=[];checks=0;rss=[]
    for n,d in ((2,0),(8,100),(63,225),(129,1000),(256,1000),(512,2048),(1024,4096)):
        for fail in (False,True):
            p,c,raw=case(n,d,rng.randrange(2**31),fail);blob=pack(p,c,raw)
            assert replay_direct(p,c,blob)==replay(p,c,raw);checks+=1
            if d>1:
                assert replay_direct(p,c,blob,max_work=d-1)==replay(p,c,raw,max_work=d-1);checks+=1
            for bad in (blob[:-1],blob+b"\0",b"X"+blob[1:],blob[:5]+b"\xff"*4+blob[9:],blob[:9]+b"\xff"*4+blob[13:]):
                assert replay_direct(p,c,bad).status=="invalid";checks+=1
            if d:
                for bad in (blob[:-1]+b"\x02",blob[:-1]+bytes([blob[-1]^1])):
                    assert replay_direct(p,c,bad).status=="invalid";checks+=1
                if n%8:
                    ml,count=HEADER.unpack_from(blob,len(MAGIC));i=len(MAGIC)+HEADER.size+ml+(n+7)//8-1
                    bad=blob[:i]+bytes([blob[i]|128])+blob[i+1:]
                    assert replay_direct(p,c,bad).status=="invalid";checks+=1
            wrong=Claim("wrong","transition",c.after,c.before)
            assert replay_direct(p,wrong,blob).status=="invalid";checks+=1
            routes={"json":lambda:replay(p,c,raw),"direct":lambda:replay_direct(p,c,blob),
                    "binary_end_to_end":lambda:replay_direct(p,c,pack(p,c,produce(p,c))),
                    "json_end_to_end":lambda:replay(p,c,produce(p,c))}
            times={k:[] for k in routes};peak={}
            for f in routes.values():f()
            for _ in range(7):
                order=list(routes);rng.shuffle(order)
                for k in order:
                    t=time.perf_counter_ns();assert routes[k]().status=="valid";times[k].append(time.perf_counter_ns()-t)
            for k,f in routes.items():
                tracemalloc.start();f();peak[k]=tracemalloc.get_traced_memory()[1];tracemalloc.stop()
            rows.append({"width":n,"gates":d,"verdict":"FAIL" if fail else "PASS","json_bytes":len(raw),"binary_bytes":len(blob),"samples_ns":times,"medians_ns":{k:statistics.median(v) for k,v in times.items()},"tracemalloc_peak_bytes":peak})
    if sys.platform in ("linux","darwin"):
        for n,d in ((129,1000),(1024,4096)):
            for seed in (811,812,813):
                for mode in ("json","direct"):
                    s=subprocess.check_output([sys.executable,"-I",__file__,"--rss",mode,str(n),str(d),str(seed)],text=True)
                    rss.append({"width":n,"gates":d,"seed":seed,**json.loads(s)})
    pathlib.Path(sys.argv[1]).write_text(json.dumps({"scope":"research-only codec; logical budget checked before row replay, as in JSON; no public integration; RSS high-water includes prepared inputs","checks":checks,"rows":rows,"rss":rss},indent=2)+"\n")
if __name__=="__main__":
    if sys.argv[1]=="--rss":rss_child(sys.argv[2],*map(int,sys.argv[3:]))
    else:main()

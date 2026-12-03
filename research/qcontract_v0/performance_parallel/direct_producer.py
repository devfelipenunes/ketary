"""Research-only direct producer for the #811 binary format.
Use the complete #811 independent reader, not an assertion-only benchmark."""
import json,random,time,statistics,tracemalloc,pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from direct_binary import MAGIC,HEADER,pack,replay_direct,case
from qcontract.models import Observable,Operation,ProgramIR,canonical
from qcontract.portable_clifford import MAX_BYTES,MAX_TRACE,identity,validate_inputs,produce,replay
from qcontract.wide_clifford import admit,step

def produce_direct(program,claim,*,max_work=2_000_000):
    validate_inputs(program,claim,max_work)
    count=len(program.operations)
    if count>MAX_TRACE or count>max_work or not admit(program,claim.after,max_work):return None
    ident=identity(program,claim)
    meta=canonical({**ident,"verdict":"PASS"})
    size=(program.width+7)//8;stride=2*size+1
    start=len(MAGIC)+HEADER.size+len(meta);total=start+stride*count
    if total>MAX_BYTES:raise ValueError("cap")
    blob=bytearray(total);blob[:len(MAGIC)]=MAGIC
    HEADER.pack_into(blob,len(MAGIC),len(meta),count)
    pos=start;current=claim.after.mask_for(program.width)
    for op in reversed(program.operations):
        current=step(current,op);x,z,s=current
        blob[pos:pos+size]=x.to_bytes(size,"little")
        blob[pos+size:pos+2*size]=z.to_bytes(size,"little")
        blob[pos+2*size]=s;pos+=stride
    if Observable(program.width,*current)!=claim.before:
        meta=canonical({**ident,"verdict":"FAIL"})
    if len(meta)!=start-len(MAGIC)-HEADER.size:raise ArithmeticError("metadata size")
    blob[len(MAGIC)+HEADER.size:start]=meta
    return bytes(blob)

def rss_consumer(mode,folder):
    import resource
    from qcontract.models import ProgramIR
    from qcontract.contracts import Claim
    folder=pathlib.Path(folder)
    # No producer, alternate certificate or intermediate decoded trace in this process.
    p=ProgramIR.from_json((folder/"program.json").read_bytes())
    # Reconstruct typed claim from the trusted fixture, without reading either certificate.
    data=json.loads((folder/"claim.json").read_bytes())
    a=Observable(p.width,*data["after"]);b=Observable(p.width,*data["before"])
    c=Claim(data["name"],"transition",a,b)
    raw=(folder/("certificate.json" if mode=="json" else "certificate.bin")).read_bytes()
    def proc_status():
        if sys.platform!="linux":return None
        return {k:int(v.split()[0]) for k,v in (s.split(":",1) for s in pathlib.Path("/proc/self/status").read_text().splitlines() if s.startswith(("VmRSS:","VmHWM:")))}
    reset=False
    if sys.platform=="linux":
        try:
            pathlib.Path("/proc/self/clear_refs").write_text("5\n")
            reset=True
        except OSError:pass
    proc_before=proc_status()
    before=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    r=replay(p,c,raw) if mode=="json" else replay_direct(p,c,raw)
    assert r.status=="valid"
    after=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps({"mode":mode,"before":before,"after":after,"unit":"bytes" if sys.platform=="darwin" else "KiB","linux_reset_hwm":reset,"linux_before_kib":proc_before,"linux_after_kib":proc_status()}))

def main():
    import tempfile,subprocess
    rng=random.Random(8122026);rows=[];controls=0;rss=[]
    for n,d in ((2,0),(8,100),(63,225),(129,1000),(256,1000),(512,2048),(1024,4096)):
        for fail in (False,True):
            p,c,raw=case(n,d,rng.randrange(2**31),fail);blob=produce_direct(p,c)
            assert blob==pack(p,c,raw)
            assert replay_direct(p,c,blob)==replay(p,c,raw);controls+=2
            if d>1:assert produce_direct(p,c,max_work=d-1) is None;controls+=1
            bad=p.then(ProgramIR(n,(Operation("t",(0,)),)))
            assert produce_direct(bad,c) is None;controls+=1
            for v in (blob[:-1],blob+b"\0",b"X"+blob[1:]):
                assert replay_direct(p,c,v).status=="invalid";controls+=1
            routes={"json_e2e":lambda:replay(p,c,produce(p,c)),
                    "bridge_e2e":lambda:replay_direct(p,c,pack(p,c,produce(p,c))),
                    "direct_e2e":lambda:replay_direct(p,c,produce_direct(p,c))}
            samples={k:[] for k in routes};peaks={}
            for f in routes.values():assert f().status=="valid"
            for _ in range(7):
                order=list(routes);rng.shuffle(order)
                for k in order:
                    t=time.perf_counter_ns();assert routes[k]().status=="valid";samples[k].append(time.perf_counter_ns()-t)
            for k,f in routes.items():
                tracemalloc.start();f();peaks[k]=tracemalloc.get_traced_memory()[1];tracemalloc.stop()
            rows.append({"width":n,"gates":d,"verdict":"FAIL" if fail else "PASS","samples_ns":samples,"medians_ns":{k:statistics.median(v) for k,v in samples.items()},"peaks":peaks,"json_bytes":len(raw),"binary_bytes":len(blob)})
            if n==1024 and sys.platform in ("linux","darwin"):
                with tempfile.TemporaryDirectory() as tmp:
                    folder=pathlib.Path(tmp)
                    (folder/"program.json").write_bytes(p.to_json())
                    (folder/"claim.json").write_bytes(canonical({"name":c.name,"after":[c.after.x,c.after.z,c.after.sign],"before":[c.before.x,c.before.z,c.before.sign]}))
                    (folder/"certificate.json").write_bytes(raw);(folder/"certificate.bin").write_bytes(blob)
                    for rep in range(3):
                        for mode in ("json","binary"):
                            result=subprocess.check_output([sys.executable,"-I",__file__,"--rss",mode,tmp],text=True)
                            rss.append({"verdict":"FAIL" if fail else "PASS","rep":rep,**json.loads(result)})
    pathlib.Path(sys.argv[1]).write_text(json.dumps({"scope":"research only; same binary bytes as bridge, full independent replay, fresh consumer high-water RSS includes interpreter and one input representation","controls":controls,"rows":rows,"rss":rss},indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":
    if sys.argv[1]=="--rss":rss_consumer(sys.argv[2],sys.argv[3])
    else:main()

"""O08 research-only independent local-table replay and Linux process profile.

Derive local tables from the generator multiplication checker, not the
producer's bit-sliced equations. This is an experiment on trusted generated
canonical reports, not a replacement for the public untrusted-input reader.
"""
import json,sys,random,time,resource,subprocess,tempfile,os,hashlib
from pathlib import Path
from qcontract import ProgramIR,ContractIR,Observable,transition
from qcontract.models import Operation
from qcontract.portable_clifford import independent_step
from qcontract.compact_evidence import produce_compact,check_compact
from qcontract.sdk_session import SDKSession

GATES=("h","s","sdg","x","z","cx")

def table(g):
    n=2 if g=="cx" else 1;op=Operation(g,tuple(range(n)));rows=[]
    for i in range(1<<(2*n)):
        x=i&((1<<n)-1);z=i>>n
        out=independent_step(Observable(n,x,z),op)
        rows.append((out.x|(out.z<<n),out.sign))
    return tuple(rows)

def table_replay(program,afters,interval=0):
    """Full independent gate traversal; not succinct. All columns bounded."""
    tables={g:table(g) for g in GATES};n=program.width;m=len(afters)
    assert 1<=m<=64
    allbits=(1<<m)-1
    xs=[0]*n;zs=[0]*n;signs=0
    for i,o in enumerate(afters):
        x,z,s=o.mask_for(n);bit=1<<i;signs|=s*bit
        for j in range(n):
            if x>>j&1:xs[j]|=bit
            if z>>j&1:zs[j]|=bit
    def unpack():
        x=[0]*m;z=[0]*m
        for j in range(n):
            for column,out in ((xs[j],x),(zs[j],z)):
                while column:
                    low=column&-column;out[low.bit_length()-1]|=1<<j;column^=low
        return tuple(Observable(n,a,b,signs>>i&1) for i,(a,b) in enumerate(zip(x,z,strict=True)))
    points=[]
    for j,op in enumerate(reversed(program.operations),1):
        wires=op.wires;k=len(wires)
        columns=tuple(xs[i] for i in wires)+tuple(zs[i] for i in wires)
        outputs=[0]*(2*k)
        # Partition claim bits by the *input* local truth table, then gather
        # generator-derived output bits. No producer equation or producer call.
        for pattern,(new,flip) in enumerate(tables[op.gate]):
            mask=allbits
            for b,column in enumerate(columns):mask &= column if pattern>>b&1 else ~column
            if not mask:continue
            if flip:signs^=mask
            for b in range(2*k):
                if new>>b&1:outputs[b]|=mask
        for b,i in enumerate(wires):xs[i]=outputs[b];zs[i]=outputs[b+k]
        if interval and (j%interval==0 or j==len(program.operations)):points.append((j,unpack()))
    return unpack(),points

def verify_table_on_fixture(p,plan,raw,interval):
    # Input comes from our own producer. This deliberately does not serve as
    # a parser/authorization interface for untrusted bytes.
    obj=json.loads(raw);images,points=table_replay(p,tuple(c.after for c in plan.claims),interval)
    verdicts=[]
    for i,(c,o,row) in enumerate(zip(plan.claims,images,obj["rows"],strict=True)):
        want="PASS" if (o==c.before if c.domain=="transition" else not o.x and not o.sign) else "FAIL"
        assert row["verdict"]==want
        assert row["points"]==[[j,v[i].x,v[i].z,v[i].sign] for j,v in points]
        verdicts.append(want)
    return tuple(verdicts)

def worker(mode,folder,interval):
    # Linux-only process limits; memory includes interpreter/inputs/outputs.
    resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2))
    resource.setrlimit(resource.RLIMIT_CPU,(120,125))
    p=ProgramIR.from_json((folder/"program.json").read_bytes())
    plan=ContractIR.from_json((folder/"contract.json").read_bytes())
    raw=None if mode=="produce" else (folder/"report.json").read_bytes()
    t=time.perf_counter_ns();cpu=time.process_time_ns()
    if mode=="produce":
        raw=produce_compact(p,plan,interval=interval);assert raw is not None
        result=tuple(r["verdict"] for r in json.loads(raw)["rows"])
    elif mode=="scalar":
        r=check_compact(p,plan,raw);assert r.status=="valid";result=r.verdicts
    elif mode=="table":
        result=verify_table_on_fixture(p,plan,raw,interval)
    elif mode=="session":
        r=SDKSession().verify(p,plan,portable=False);result=tuple(x.verdict for x in r.rows)
    else:raise ValueError(mode)
    wall=time.perf_counter_ns()-t;cpu=time.process_time_ns()-cpu
    if mode=="produce":(folder/"report.json").write_bytes(raw)
    print(json.dumps({"mode":mode,"wall_ms":wall/1e6,"cpu_ms":cpu/1e6,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"evidence_bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"verdicts":result}))

def fixture(n,k,m,seed):
    import stim
    rng=random.Random(seed);ops=[];c=stim.Circuit()
    names={"h":"H","s":"S","sdg":"S_DAG","x":"X","z":"Z","cx":"CX"}
    c.append("I",[n-1])
    for _ in range(k):
        g=rng.choice(GATES);op=Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1)))
        ops.append(op);c.append(names[g],list(op.wires))
    inv=c.to_tableau().inverse();claims=[]
    for i in range(m):
        a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),i%2)
        text=("-" if a.sign else "+")+"".join("IXZY"[((a.x>>w)&1)+2*((a.z>>w)&1)] for w in range(n))
        image=str(inv(stim.PauliString(text)))
        b=Observable.from_label(("-" if image.startswith("-") else "")+image[1:][::-1].replace("_","I"))
        if i%4==3:b=Observable(n,b.x,b.z,b.sign^1)
        claims.append(transition(str(i),before=b,after=a))
    return ProgramIR(n,tuple(ops)),ContractIR(n,tuple(claims))

def main():
    if len(sys.argv)==5 and sys.argv[1]=="worker":
        worker(sys.argv[2],Path(sys.argv[3]),int(sys.argv[4]));return
    rows=[]
    # Each local truth table is checked exhaustively against generator algebra.
    for g in GATES:
        n=2 if g=="cx" else 1;p=ProgramIR(n,(Operation(g,tuple(range(n))),))
        afters=tuple(Observable(n,x,z,s) for x in range(1<<n) for z in range(1<<n) for s in (0,1))
        assert table_replay(p,afters)[0]==tuple(independent_step(o,p.operations[0]) for o in afters)
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for n,k,m,interval in ((16,256,8,0),(128,4096,32,0),(1024,30000,64,0),(1024,30000,64,4096)):
            p,plan=fixture(n,k,m,71)
            (folder/"program.json").write_bytes(p.to_json());(folder/"contract.json").write_bytes(plan.to_json())
            result={}
            for mode in ("produce","scalar","table","session"):
                samples=[]
                for _ in range(3):
                    begin=time.perf_counter_ns()
                    proc=subprocess.run([sys.executable,"-I",str(Path(__file__).resolve()),"worker",mode,str(folder),str(interval)],text=True,capture_output=True,timeout=150,check=True)
                    item=json.loads(proc.stdout);item["subprocess_wall_ms"]=(time.perf_counter_ns()-begin)/1e6
                    assert item["verdicts"]==["FAIL" if i%4==3 else "PASS" for i in range(m)]
                    samples.append(item)
                assert len({s["sha256"] for s in samples})==1
                result[mode]=samples
            assert len({s["sha256"] for mode in result.values() for s in mode})==1
            row={"width":n,"gates":k,"claims":m,"interval":interval,"program":p.digest,"contract":plan.digest,"samples":result}
            rows.append(row)
            import statistics
            med=lambda mode,key:statistics.median(x[key] for x in result[mode])
            print(json.dumps({"profile":{"width":n,"gates":k,"claims":m,"interval":interval,"scalar_ms":med("scalar","wall_ms"),"table_ms":med("table","wall_ms"),"scalar_rss_kib":med("scalar","peak_rss_kib"),"table_rss_kib":med("table","peak_rss_kib"),"speedup":med("scalar","wall_ms")/med("table","wall_ms"),"producer_rss_kib":med("produce","peak_rss_kib"),"producer_ms":med("produce","wall_ms")}}),flush=True)
            Path(sys.argv[1]).write_text(json.dumps({"scope":"trusted generated fixtures; experimental table replay, not a production parser; Linux RLIMIT_AS 512 MiB, CPU 120 s, wall 150 s per worker; RSS includes interpreter and input allocation; full gate traversal; no guarantee on other inputs/platforms","rows":rows},indent=2))
    print(json.dumps({"summary":{"cases":len(rows),"subprocesses":len(rows)*4*3,"width":1024}}))
if __name__=="__main__":main()

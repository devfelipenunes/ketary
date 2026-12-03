"""Reproduce Alpha lifecycle performance on two isolated installed wheels.

Run with explicit interpreter paths and owner-controlled host. Each child
builds the identical fixture, warms the actual operation and times only
bind/verify/export/replay. Process startup excluded; alternating child
order controls some drift, not OS noise. No claim of dedicated hardware
merely from running this script.
"""
import hashlib,json,os,pathlib,platform,random,statistics,subprocess,sys,time
CASES=((8,100,1),(8,100,10),(64,1000,10),(1024,4096,64))

def child(n,d,count):
    from qcontract import Circuit, ContractIR, Observable, transition
    from qcontract.sdk_workflow import bind,SDKPolicy
    from qcontract.wide_clifford import image
    rng=random.Random(81807+n+d+count);c=Circuit(n)
    for _ in range(d):
        g=rng.choice(("h","s","sdg","x","z","cx"));c.append(g,*rng.sample(range(n),2 if g=="cx" else 1))
    p=c.snapshot();claims=[]
    for i in range(count):
        a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2));b=image(p,a).image
        claims.append(transition("c"+str(i),before=b,after=a))
    def lifecycle():
        flow=bind(ContractIR(n,tuple(claims)),policy=SDKPolicy(portable=True))
        report=flow.verify(p);report.require(portable=True)
        assert flow.replay(p,report.evidence).established
        return (report.program_digest,report.contract_digest,hashlib.sha256(report.evidence).hexdigest(),tuple(r.verdict for r in report.rows))
    identity=lifecycle()
    samples=[]
    for _ in range(3):
        t=time.perf_counter_ns();got=lifecycle();samples.append(time.perf_counter_ns()-t);assert got==identity
    assert sys.prefix != sys.base_prefix, "isolated virtual environment required"
    from qcontract import portable_clifford, sdk_workflow, compact_evidence
    module_hashes={m.__name__:hashlib.sha256(pathlib.Path(m.__file__).read_bytes()).hexdigest() for m in (portable_clifford,sdk_workflow,compact_evidence)}
    print(json.dumps({"identity":identity,"samples_ns":samples,"python":sys.version,"platform":platform.platform(),"prefix":sys.prefix,"module_hashes":module_hashes}))

def main():
    if len(sys.argv)>1 and sys.argv[1]=="--child":
        child(*map(int,sys.argv[2:]));return
    ref,candidate,out=sys.argv[1:]
    # Preserve venv symlink paths; resolving the executable itself can bypass the venv.
    interpreters={"reference":os.path.abspath(ref),"candidate":os.path.abspath(candidate)}
    assert all(pathlib.Path(p).is_file() for p in interpreters.values()) and interpreters["reference"]!=interpreters["candidate"]
    prefixes={}
    rows=[];rng=random.Random(818071)
    for n,d,m in CASES:
        samples={k:[] for k in interpreters};identity=None
        for rep in range(7):
            order=list(interpreters);rng.shuffle(order)
            for k in order:
                raw=subprocess.check_output([interpreters[k],"-I",str(pathlib.Path(__file__).resolve()),"--child",str(n),str(d),str(m)],text=True,timeout=120)
                result=json.loads(raw)
                if identity is None:identity=result["identity"]
                assert result["identity"]==identity and result["python"].startswith("3.12"),result
                prefixes.setdefault(k,result["prefix"]);assert prefixes[k]==result["prefix"]
                if len(prefixes)==2:assert prefixes["reference"]!=prefixes["candidate"],"same environment"
                samples[k].append({"order":order,"rep":rep,"ns":result["samples_ns"],"python":result["python"],"platform":result["platform"],"prefix":result["prefix"],"module_hashes":result["module_hashes"]})
        med={k:statistics.median([statistics.median(r["ns"]) for r in v]) for k,v in samples.items()}
        rows.append({"width":n,"gates":d,"claims":m,"identity":identity,"raw":samples,"median_of_pair_blocks_ns":med})
    pathlib.Path(out).write_text(json.dumps({"scope":"interleaved isolated interpreter blocks, same evidence identity, 7 rounds of 3 timings; no automatic dedicated-host claim","host":{"platform":platform.platform(),"cpu_count":os.cpu_count(),"affinity":sorted(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else None},"rows":rows},indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()

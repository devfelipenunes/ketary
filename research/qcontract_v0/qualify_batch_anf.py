"""Verify ANF from independent truth tables and matched installed batch replay.
No timing assertions on shared runners. The parent #808 is the comparator.
"""
import hashlib, importlib.util, json, pathlib, random, statistics, sys, time
from qcontract import portable_clifford as c, compact_evidence as ce
from qcontract.models import Observable, ProgramIR, Operation, canonical
from qcontract.contracts import Claim, ContractIR
from qcontract.wide_clifford import image
GATES=("h","s","sdg","x","z","cx")
def main():
    path,out=map(pathlib.Path,sys.argv[1:])
    spec=importlib.util.spec_from_file_location("qcontract._batch_reference",path)
    r=importlib.util.module_from_spec(spec);sys.modules[spec.name]=r;spec.loader.exec_module(r)
    rng=random.Random(808203);truth=0;images=0;checkpoints=0;reject=0;rows=[]
    for g in GATES:
        t=r._local_table(g);k=4 if g=="cx" else 2
        for pat,(new,flip) in enumerate(t):
            cols=[(pat>>i)&1 for i in range(k)];outputs=[]
            for terms in c._local_polynomials(g):
                v=0
                for term in terms:
                    x=1
                    for i in term:x &= cols[i]
                    v ^= x
                outputs.append(v)
            assert sum(x<<i for i,x in enumerate(outputs[:-1]))==new and outputs[-1]==flip
            truth+=1
    assert c._local_polynomials.cache_info().currsize==6
    for n,d in ((2,0),(2,1),(8,255),(64,256),(129,257),(256,513),(1024,4096)):
        p=ProgramIR(n,tuple(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))) for g in [rng.choice(GATES) for _ in range(d)]))
        for m in (1,4,10,64):
            a=tuple(Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2)) for _ in range(m));expected=[];got=[]
            def record(buf):
                def cb(j,values):buf.append((j,values));return True
                return cb
            b=r._table_replay_admitted(p,a,256,checkpoint=record(expected));v=c._table_replay_admitted(p,a,256,checkpoint=record(got))
            assert b==v and expected==got
            assert v==tuple(image(p,o).image for o in a)
            checkpoints+=len(got);images+=m
            if got:
                assert c._table_replay_admitted(p,a,256,checkpoint=lambda j,values:False) is None;reject+=1
            if m>=4 and d>=max(64,n):
                plan=ContractIR(n,tuple(Claim("c"+str(i),"transition",o,Observable(n,v[i].x,v[i].z,v[i].sign^(i%2))) for i,o in enumerate(a)))
                for interval in (0,256):
                    raw=ce.produce_compact(p,plan,interval=interval);new=ce.check_compact(p,plan,raw);assert new.status=="valid"
                    ce._table_replay_admitted=r._table_replay_admitted
                    try:assert ce.check_compact(p,plan,raw)==new
                    finally:ce._table_replay_admitted=c._table_replay_admitted
                    obj=json.loads(raw);obj["rows"][0]["verdict"]="FAIL" if obj["rows"][0]["verdict"]=="PASS" else "PASS"
                    assert ce.check_compact(p,plan,canonical(obj)).status=="invalid";reject+=1
                    if interval:
                        obj=json.loads(raw);obj["rows"][0]["points"][0][3]^=1
                        assert ce.check_compact(p,plan,canonical(obj)).status=="invalid";reject+=1
            if d:
                samples=[[],[]]
                for rep in range(7):
                    for i in ([0,1] if rep%2 else [1,0]):
                        f=(r,c)[i]._table_replay_admitted;t=time.perf_counter_ns();ans=f(p,a);elapsed=time.perf_counter_ns()-t
                        assert ans==b;samples[i].append(elapsed)
                med=[statistics.median(x) for x in samples]
                rows.append({"width":n,"gates":d,"claims":m,"reference_ns":samples[0],"candidate_ns":samples[1],"median_ns":med,"speedup":med[0]/med[1]})
    # Larger aggregate workloads are sequential bounded calls, not larger plans.
    aggregate=[]
    n,d=64,1000
    p=ProgramIR(n,tuple(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))) for g in [rng.choice(GATES) for _ in range(d)]))
    for count in (100,1000):
        afters=tuple(Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2)) for _ in range(count))
        chunks=[afters[i:i+64] for i in range(0,count,64)]
        assert sum(len(ch)*d for ch in chunks)<=2_000_000
        samples=[[],[]]
        expected=tuple(o for chunk in chunks for o in r._table_replay_admitted(p,chunk))
        for rep in range(5):
            for i in ([0,1] if rep%2 else [1,0]):
                f=(r,c)[i]._table_replay_admitted;t=time.perf_counter_ns()
                got=tuple(o for chunk in chunks for o in f(p,chunk));samples[i].append(time.perf_counter_ns()-t)
                assert got==expected
        aggregate.append({"claims":count,"chunks":len(chunks),"logical_work":count*d,"reference_ns":samples[0],"candidate_ns":samples[1]})
    report={"scope":"Installed Python 3.12, independent full replay, shared CI, no format change or widening of bounds",
            "parent":"143ade86840986e07cb7d9011b06e269136f4bd6","reference_source_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
            "candidate_source_sha256":hashlib.sha256(pathlib.Path(c.__file__).read_bytes()).hexdigest(),
            "truth_rows":truth,"images":images,"checkpoints":checkpoints,"negative_controls":reject,"rows":rows,"aggregate":aggregate}
    out.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print({k:report[k] for k in ("truth_rows","images","checkpoints","negative_controls")})
if __name__=="__main__":main()

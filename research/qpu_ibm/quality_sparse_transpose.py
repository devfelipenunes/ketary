"""Research-only paired replay transpose candidate. Never changes installed runtime."""
import hashlib,inspect,json,random,statistics,sys,time
from pathlib import Path
from qcontract import portable_clifford as pc
from qcontract.models import Observable,ProgramIR,Operation

def main():
    old=pc._table_replay_admitted
    source=inspect.getsource(old)
    anchor='''        for j in range(n):
            if x>>j&1:xs[j]|=bit
            if z>>j&1:zs[j]|=bit'''
    replacement='''        for mask,out in ((x,xs),(z,zs)):
            if mask.bit_count() <= n//4:
                while mask:
                    low=mask&-mask;out[low.bit_length()-1]|=bit;mask^=low
            else:
                for j in range(n):
                    if mask>>j&1:out[j]|=bit'''
    if source.count(anchor)!=1:raise RuntimeError("baseline source changed")
    # Only trusted installed source, fixed replacement, isolated globals.
    # Do not patch the SDK or use this method with untrusted input.
    ns=dict(vars(pc));exec(compile(source.replace(anchor,replacement),"<research-candidate>","exec"),ns)
    new=ns[old.__name__]
    rng=random.Random(42);rows=[]
    for n,m in ((8,1),(64,8),(256,32),(1024,64)):
        p=ProgramIR(n,tuple([Operation("h",(0,))]+[Operation("cx",(0,i)) for i in range(1,n)]))
        for kind in ("sparse","dense"):
            if kind=="sparse":
                a=tuple([Observable(n,(1<<n)-1,0)]+[Observable(n,0,1|(1<<i)) for i in range(1,m)])
            else:
                a=tuple(Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2)) for _ in range(m))
            assert old(p,a)==new(p,a)
            for interval in (256,4096):
                b=[];c=[]
                r1=old(p,a,interval,checkpoint=lambda j,v:b.append((j,v)) is None)
                r2=new(p,a,interval,checkpoint=lambda j,v:c.append((j,v)) is None)
                assert r1==r2 and b==c and b
                assert old(p,a,interval,checkpoint=lambda j,v:False) is None
                assert new(p,a,interval,checkpoint=lambda j,v:False) is None
            raw=[[],[]];arms=(old,new)
            for _ in range(5):
                for fn in arms:fn(p,a)
            for _ in range(31):
                order=[0,1];rng.shuffle(order)
                for i in order:
                    t=time.perf_counter_ns();arms[i](p,a);raw[i].append(time.perf_counter_ns()-t)
            med=[statistics.median(x) for x in raw]
            rows.append({"width":n,"claims":m,"gates":len(p.operations),"mask_family":kind,
                         "program":p.digest,"baseline_ns":raw[0],"candidate_ns":raw[1],
                         "baseline_median_ns":med[0],"candidate_median_ns":med[1],
                         "median_reduction":1-med[1]/med[0],"parity":"PASS","checkpoint_controls":"PASS"})
    result={"python":sys.version,"baseline_function_sha256":hashlib.sha256(source.encode()).hexdigest(),
            "rows":rows,"scope":"shared CI, private routine only, no end-to-end speedup claim or runtime promotion"}
    Path("quality-sparse-transpose.json").write_text(json.dumps(result,indent=2))
    print(json.dumps([{k:r[k] for k in ("width","claims","mask_family","median_reduction","parity")} for r in rows]))
if __name__=="__main__":main()

"""Trusted-process incremental prototype. Not persistent or a sandbox."""
from dataclasses import dataclass
from collections import OrderedDict
from itertools import chain
from pathlib import Path
import runpy, json, time, statistics, tracemalloc
from qcontract_v0_preview import Circuit,Observable,ContractIR,transition,verify
from qcontract_v0_preview.models import ProgramIR,MAX_GATES
from qcontract_v0_preview.contracts import Claim
from qcontract_v0_preview.portable_clifford import replay,produce

base=runpy.run_path(str(Path(__file__).with_name("linear_composition.py")))
linear=base["linear"]

@dataclass(frozen=True,slots=True)
class Result:
    status:str
    program:ProgramIR|None=None
    claim:Claim|None=None
    logical_steps:int=0
    replayed_steps:int=0
    hits:int=0

class Session:
    """Only successful exact bytes from the current verifier are retained.
    No import/export, no sharing across sessions or versions.
    Logical budget charges full chain even on cache hit.
    """
    def __init__(self,cap=256,byte_cap=16_000_000):
        if type(cap) is not int or not 1<=cap<=256:raise ValueError("entry cap")
        if type(byte_cap) is not int or not 1<=byte_cap<=16_000_000:raise ValueError("byte cap")
        self._cap=cap;self._byte_cap=byte_cap;self._bytes=0;self._cache=OrderedDict()
    def clear(self):
        self._cache.clear();self._bytes=0
    def check(self,leaves,*,max_work=2_000_000):
        if type(max_work) is not int or not 1<=max_work<=2_000_000:raise ValueError("logical work")
        if type(leaves) is not tuple or not 1<=len(leaves)<=256:raise ValueError("bounded leaves")
        n=None;previous=None;total=0;size=0
        for item in leaves:
            if type(item) is not tuple or len(item)!=3:return Result("invalid")
            p,c,raw=item
            if type(p) is not ProgramIR or type(c) is not Claim or c.domain!="transition" or type(raw) is not bytes:return Result("invalid")
            if n is None:n=p.width
            if p.width!=n:return Result("invalid")
            try:c.legacy_masks(n)
            except (ValueError,TypeError):return Result("invalid")
            if previous is not None and previous!=c.before:return Result("invalid")
            previous=c.after;total+=len(p.operations);size+=len(raw)
            if total>MAX_GATES or size>16_000_000:return Result("unavailable")
        if total>max_work:return Result("exhausted")
        logical=actual=hits=0
        for p,c,raw in leaves:
            # Exact canonical bytes, not digest alone; bounded serialized key.
            key=(p.to_json(),c,raw)
            count=len(p.operations)
            if key in self._cache:
                self._cache.move_to_end(key);hits+=1
            else:
                r=replay(p,c,raw,max_work=max(1,max_work-logical))
                actual+=r.checked_steps
                if r.status!="valid":return Result(r.status,logical_steps=logical,replayed_steps=actual,hits=hits)
                if r.verdict!="PASS":return Result("invalid",logical_steps=logical,replayed_steps=actual,hits=hits)
                assert r.checked_steps==count
                cost=len(key[0])+len(raw)+len(c.name.encode())+512
                if cost<=self._byte_cap:
                    while self._cache and (len(self._cache)>=self._cap or self._bytes+cost>self._byte_cap):
                        _,v=self._cache.popitem(last=False);self._bytes-=v
                    self._cache[key]=cost;self._bytes+=cost
            logical+=count
        assert logical==total
        program=ProgramIR(n,tuple(chain.from_iterable(p.operations for p,_,_ in leaves)))
        claim=transition("composed",before=leaves[0][1].before,after=leaves[-1][1].after)
        return Result("valid",program,claim,logical,actual,hits)

def chain_of(n):
    z,x=map(Observable.from_label,("Z","X"))
    p=Circuit(1)
    for _ in range(17):p.h(0)
    p=p.snapshot()
    out=[]
    for i in range(n):
        c=transition(f"module_{i}",before=z if i%2==0 else x,after=x if i%2==0 else z)
        out.append((p,c,produce(p,c)))
    return tuple(out)

def change(leaves,i):
    p,c,_=leaves[i]
    q=p.then(Circuit(1).h(0).h(0).snapshot())
    return leaves[:i]+((q,c,produce(q,c)),)+leaves[i+1:]

def main():
    rows=[];controls=0
    for n in (4,16,32,64,128,256):
        leaves=chain_of(n);changed=change(leaves,n//2)
        s=Session();cold=s.check(leaves)
        assert cold.status=="valid" and cold.replayed_steps==17*n
        warm=s.check(changed);fresh=linear(changed)
        assert warm.status=="valid" and (warm.program,warm.claim)==(fresh.program,fresh.claim)
        assert (warm.hits,warm.replayed_steps,warm.logical_steps)==(n-1,19,17*n+2)
        assert verify(warm.program,ContractIR(1,(warm.claim,)))[0].status=="PASS"
        assert s.check(changed,max_work=17*n+1).status=="exhausted"
        p,c,raw=changed[n//2]
        assert s.check(changed[:n//2]+((p,c,b"{}"),)+changed[n//2+1:]).status=="invalid"
        assert s.check(changed[:n//2]+((p,c,leaves[n//2][2]),)+changed[n//2+1:]).status=="invalid"
        assert Session(cap=1).check(changed).status=="valid"
        s.clear();assert s.check(changed).replayed_steps==17*n+2
        controls+=8
        samples={"fresh_linear":[],"incremental":[]}
        for _ in range(7):
            s=Session();s.check(leaves)
            for name,fn in (("fresh_linear",lambda:linear(changed)),("incremental",lambda:s.check(changed))):
                t=time.perf_counter_ns();fn();samples[name].append((time.perf_counter_ns()-t)/1e6)
        s=Session();tracemalloc.start();s.check(leaves);s.check(changed);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        rows.append({"modules":n,"full_logical_steps":17*n+2,"replayed_steps":warm.replayed_steps,"hits":warm.hits,
                     "median_ms":{k:statistics.median(v) for k,v in samples.items()},"samples_ms":samples,
                     "peak_python_alloc_bytes":peak,"cache_bytes_estimate":s._bytes})
    print(json.dumps({"scope":"trusted process only; budget counts full logical work; no persistent cache or adversarial Python; memory is tracemalloc plus conservative serialized key estimate, not RSS","controls":controls,"rows":rows},indent=2))
if __name__=="__main__":main()

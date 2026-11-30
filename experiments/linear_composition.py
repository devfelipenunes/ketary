"""Research prototype: linear composition of existing Transition certificates.

Every leaf is checked on every call; no trusted persistent cache, no
general DAG, no change to the installed SDK. The final claim is bound to
the concatenated program, not supplied by the caller.
"""
from dataclasses import dataclass
from itertools import chain
import json, random, statistics, time
from qcontract_v0_preview import Circuit, Observable, ContractIR, transition, verify
from qcontract_v0_preview.models import ProgramIR, MAX_GATES, canonical
from qcontract_v0_preview.contracts import Claim
from qcontract_v0_preview.portable_clifford import produce, replay
from qcontract_v0_preview.composed_evidence import compose
from qcontract_v0_preview.wide_clifford import image

@dataclass(frozen=True,slots=True)
class Result:
    status:str
    program:ProgramIR|None=None
    claim:Claim|None=None
    checked_steps:int=0

def linear(leaves,*,max_work=2_000_000,name="composed"):
    if type(max_work) is not int or not 1<=max_work<=2_000_000:
        raise ValueError("logical work")
    if type(leaves) is not tuple or not 1<=len(leaves)<=256:
        raise ValueError("bounded tuple")
    n=None; previous=None; total=0; size=0
    for leaf in leaves:
        if type(leaf) is not tuple or len(leaf)!=3:return Result("invalid")
        p,c,raw=leaf
        if type(p) is not ProgramIR or type(c) is not Claim or c.domain!="transition" or type(raw) is not bytes:return Result("invalid")
        if n is None:n=p.width
        if p.width!=n:return Result("invalid")
        try:c.legacy_masks(n)
        except (ValueError,TypeError):return Result("invalid")
        if previous is not None and c.before!=previous:return Result("invalid")
        previous=c.after;total+=len(p.operations);size+=len(raw)
        if total>MAX_GATES or size>16_000_000:return Result("unavailable")
    if total>max_work:return Result("exhausted")
    used=0
    for p,c,raw in leaves:
        # Remaining zero is only possible for an empty leaf, which still
        # requires identity and verdict validation.
        r=replay(p,c,raw,max_work=max(1,max_work-used))
        used+=r.checked_steps
        if r.status!="valid":return Result(r.status,checked_steps=used)
        if r.verdict!="PASS":return Result("invalid",checked_steps=used)
    assert used==total
    p=ProgramIR(n,tuple(chain.from_iterable(p.operations for p,_,_ in leaves)))
    c=transition(name,before=leaves[0][1].before,after=leaves[-1][1].after)
    return Result("valid",p,c,used)

def leaf(p,c):
    r=produce(p,c)
    assert r is not None
    return p,c,r

def repeated(count):
    z,x=map(Observable.from_label,("Z","X"))
    p=Circuit(1)
    for _ in range(17):p.h(0)
    p=p.snapshot()
    a=leaf(p,transition("zx",before=z,after=x));b=leaf(p,transition("xz",before=x,after=z))
    return tuple(a if i%2==0 else b for i in range(count))

def fold(leaves):
    p,c,raw=leaves[0];steps=0
    for q,d,e in leaves[1:]:
        r=compose(p,c,raw,q,d,e)
        assert r.status=="valid"
        steps+=r.checked_steps;p,c=r.program,r.claim
        raw=produce(p,c)
        assert raw is not None
    return p,c,steps

def random_leaves(n,count,rng):
    programs=[]
    for _ in range(count):
        c=Circuit(n)
        for _ in range(8):
            g=rng.choice(("h","s","sdg","x","z","cx"))
            c.append(g,*rng.sample(range(n),2 if g=="cx" else 1))
        programs.append(c.snapshot())
    after=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2))
    result=[]
    for i,p in reversed(list(enumerate(programs))):
        before=image(p,after).image
        result.append(leaf(p,transition(str(i),before=before,after=after)))
        after=before
    return tuple(reversed(result))

def main():
    checks=0;rng=random.Random(462);rows=[]
    for n in (2,64,1024):
        for count in (2,8,32):
            for _ in range(5):
                leaves=random_leaves(n,count,rng);r=linear(leaves)
                assert r.status=="valid" and r.checked_steps==count*8
                assert verify(r.program,ContractIR(n,(r.claim,)))[0].status=="PASS"
                q,c,raw=leaves[-1]
                bad=transition(c.name,before=c.before,after=Observable(n,c.after.x,c.after.z,c.after.sign^1))
                assert linear(leaves[:-1]+(leaf(q,bad),)).status=="invalid"
                assert linear(leaves[:-1]+((q,c,b"{}"),)).status=="invalid"
                assert linear(leaves,max_work=count*8-1).status=="exhausted"
                checks+=4
    leaves=repeated(2);p,c,raw=leaves[0]
    assert linear(leaves[::-1]).status=="valid" # a different, valid composition
    assert linear((leaves[0],leaves[0])).status=="invalid"
    bad=transition("negative",before=c.before,after=Observable(1,c.after.x,c.after.z,c.after.sign^1))
    assert linear((leaf(p,bad),)).status=="invalid"
    z=Observable.from_label("Z");zero=Circuit(1).snapshot()
    end=leaf(zero,transition("identity",before=z,after=z))
    assert linear(leaves+(end,),max_work=34).status=="valid"
    assert linear(leaves+((zero,end[1],b"{}"),),max_work=34).status=="invalid"
    assert linear(((Circuit(2).snapshot(),c,raw),)).status=="invalid"
    checks+=6
    for n in (2,4,8,16,32,64):
        leaves=repeated(n);r=linear(leaves);p,c,steps=fold(leaves)
        assert (r.program,r.claim)==(p,c) and r.checked_steps==17*n
        monolithic=produce(p,c)
        assert replay(p,c,monolithic).verdict=="PASS"
        timings={"linear":[],"fold":[],"monolithic_replay":[]}
        fns={"linear":lambda:linear(leaves),"fold":lambda:fold(leaves),"monolithic_replay":lambda:replay(p,c,monolithic)}
        for _ in range(5):
            keys=list(fns);rng.shuffle(keys)
            for key in keys:
                t=time.perf_counter_ns();fns[key]();timings[key].append((time.perf_counter_ns()-t)/1e6)
        rows.append({"modules":n,"gates":17*n,"linear_steps":r.checked_steps,"fold_steps":steps,
                     "median_ms":{k:statistics.median(v) for k,v in timings.items()},
                     "samples_ms":timings})
    print(json.dumps({"scope":"research linear chain, all leaves independently replayed; no cached trust or general DAG; fold includes prefix certificate regeneration","controls":checks,"rows":rows},indent=2))
if __name__=="__main__":main()

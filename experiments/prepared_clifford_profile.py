"""Prepared Clifford candidate, isolated research, not a public API."""
from dataclasses import dataclass
import random,json,time,statistics,tracemalloc,sys,resource
from collections import Counter
from qcontract_v0_preview import Circuit, Observable, ContractIR, verify, state_eigen, transition
from qcontract_v0_preview.models import ProgramIR
from qcontract_v0_preview.wide_clifford import image, Report
from qcontract_v0_preview.engine_selection import Verdict, select
import stim

@dataclass(frozen=True,slots=True,init=False)
class Prepared:
    program: ProgramIR
    digest: str
    ops: tuple
    def __init__(self,program):
        if type(program) is not ProgramIR:raise TypeError("typed program required")
        object.__setattr__(self,"program",program)
        object.__setattr__(self,"digest",program.digest)
        object.__setattr__(self,"ops",tuple((o.gate,1<<o.wires[0],1<<o.wires[1] if len(o.wires)==2 else 0) for o in reversed(program.operations)))

def propagate(ops,observable):
    x,z,s=observable.x,observable.z,observable.sign
    for gate,a,b in ops:
        xa,za=bool(x&a),bool(z&a)
        if gate=="h":
            s^=int(xa and za)
            if xa!=za:x^=a;z^=a
        elif gate in ("s","sdg"):
            if xa:s^=int(not za if gate=="s" else za);z^=a
        elif gate=="x":s^=int(za)
        elif gate=="z":s^=int(xa)
        elif gate=="cx":
            xb,zb=bool(x&b),bool(z&b)
            s^=int(xa and zb and (xb^za^True))
            if xa:x^=b
            if zb:z^=a
        else:raise ValueError("unsupported gate")
    return Observable(observable.width,x,z,s)

def prepared_verify(p,plan,*,max_work=2_000_000):
    if type(p) is not Prepared:raise TypeError("prepared input")
    if type(max_work) is not int or not 1<=max_work<=2_000_000:raise ValueError("logical work cap")
    route=select(p.program,plan,engine="wide-clifford")
    q=max_work//len(plan.claims)
    if route.engine=="unsupported":return tuple(Verdict(c.name,"UNSUPPORTED",route.engine,p.digest,q,0,route.reason) for c in plan.claims)
    out=[]
    for c in plan.claims:
        if q==0:out.append(Verdict(c.name,"INCONCLUSIVE",route.engine,p.digest,0,0));continue
        if len(p.ops)>q:r=Report("INCONCLUSIVE",p.digest,None,0,None)
        else:
            im=propagate(p.ops,c.after)
            ok=im==c.before if c.domain=="transition" else im.x==0 and im.sign==0
            r=Report("PASS" if ok else "FAIL",p.digest,im,len(p.ops),None)
        out.append(Verdict(c.name,r.status,route.engine,p.digest,q,r.work,r))
    return tuple(out)

def program(n,family,rng):
    c=Circuit(n)
    if family=="ghz":
        c.h(0)
        for i in range(1,n):c.cx(0,i)
    elif family=="graph":
        for i in range(n):c.h(i)
        for i in range(n-1):c.h(i+1).cx(i,i+1).h(i+1)
    else:
        for _ in range(n*2):
            g=rng.choice(["h","s","sdg","x","z","cx"])
            c.append(g,*rng.sample(range(n),2 if g=="cx" else 1))
    return c.snapshot()

def stim_prepare(p):
    return stim.Circuit("\n".join([f"I {p.width-1}"]+[" ".join([o.gate.upper().replace("SDG","S_DAG"),*map(str,o.wires)]) for o in p.operations]))

def obs_to_stim(o):
    return stim.PauliString(("-" if o.sign else "+")+"".join(("I","X","Z","Y")[((o.x>>i)&1)+2*((o.z>>i)&1)] for i in range(o.width)))

def stim_images(c,observables):
    return [o.before(c) for o in observables]

def measure(fn):
    t=time.perf_counter_ns();fn();return (time.perf_counter_ns()-t)/1000

def peak(fn):
    tracemalloc.start();fn();_,p=tracemalloc.get_traced_memory();tracemalloc.stop();return p

def main():
    rng=random.Random(731); checks=0; rows=[]; decisions=Counter()
    for n in (4,16,64,256,1024):
        for family in ("ghz","graph","random"):
            for k in range(4):
                p=program(n,family,rng);pr=Prepared(p);c=stim_prepare(p)
                claims=[]
                for i in range(4):
                    a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2));im=image(p,a).image
                    assert obs_to_stim(im)==obs_to_stim(a).before(c)
                    claims.append(transition(str(i),before=Observable(n,im.x,im.z,im.sign^(i%2)),after=a))
                plan=ContractIR(n,tuple(claims))
                for q in (1,32,256,2_000_000):
                    old=verify(p,plan,max_work=q);new=prepared_verify(pr,plan,max_work=q)
                    assert old==new;checks+=len(new);decisions.update(x.status for x in new)
    p=Circuit(1).t(0).snapshot();plan=ContractIR(1,(state_eigen("Z",observable=Observable.from_label("Z")),))
    assert prepared_verify(Prepared(p),plan)==verify(p,plan);checks+=1
    for n in (64,256,1024):
        for family in ("ghz","graph","random"):
            p=program(n,family,rng);pr=Prepared(p);c=stim_prepare(p)
            for count in (2,8,32):
                after=[Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2)) for _ in range(count)]
                before=[image(p,o).image for o in after]
                assert stim_images(c,[obs_to_stim(o) for o in after])==[obs_to_stim(o) for o in before]
                plan=ContractIR(n,tuple(transition(str(i),before=a,after=b) for i,(a,b) in enumerate(zip(before,after))))
                a_stim=[obs_to_stim(o) for o in after];b_stim=[obs_to_stim(o) for o in before]
                def stim_check(c):return [a.before(c)==b for a,b in zip(a_stim,b_stim)]
                assert all(stim_check(c)) and prepared_verify(pr,plan)==verify(p,plan)
                fns={"current":lambda:verify(p,plan),"prepared":lambda:prepared_verify(pr,plan),"prepare_query":lambda:prepared_verify(Prepared(p),plan),"stim_direct":lambda:stim_check(c),"stim_prepare_query":lambda:stim_check(stim_prepare(p))}
                samples={k:[] for k in fns}
                for f in fns.values():f()
                for _ in range(11):
                    keys=list(fns);rng.shuffle(keys)
                    for k in keys:samples[k].append(measure(fns[k]))
                rows.append({"width":n,"family":family,"claims":count,"gates":len(p.operations),"median_us":{k:statistics.median(v) for k,v in samples.items()},
                             "samples_us":samples,"python_peak_alloc_current":peak(fns["current"]),"python_peak_alloc_prepare_query":peak(fns["prepare_query"])})
    print(json.dumps({"scope":"research prepared snapshot vs full current verdicts; Stim direct boolean matched properties, not identical report construction; shared CI, not RSS per-route or controlled hardware","python":sys.version,"checks":checks,"decisions":dict(decisions),"rows":rows,"process_peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2))
if __name__=="__main__":main()

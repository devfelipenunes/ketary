"""Experimental basis-image preparation; NOT an SDK implementation."""
import json,random,time,statistics,sys,platform
from pathlib import Path
from qcontract import Circuit,Observable,ContractIR,state_eigen,verify
from qcontract._next_prepared import Prepared,propagate
from qcontract.next_session import VerificationSession
from qcontract.wide_clifford import image
import stim
from importlib.metadata import version
NAMES={"h":"H","s":"S","sdg":"S_DAG","x":"X","z":"Z","cx":"CX"}
def sp(o):
    return stim.PauliString(("-" if o.sign else "+")+"".join("IXZY"[((o.x>>i)&1)+2*((o.z>>i)&1)] for i in range(o.width)))
def obs(p,w):
    assert p.sign in (1,-1)
    x=z=0
    for i in range(w):
        if p[i] in (1,2):x|=1<<i
        if p[i] in (2,3):z|=1<<i
    return Observable(w,x,z,int(p.sign==-1))
def basis(p):
    pp=Prepared(p);w=p.width
    return tuple(propagate(pp.ops,Observable(w,1<<i,0)) for i in range(w))+tuple(propagate(pp.ops,Observable(w,0,1<<i)) for i in range(w))
def apply(b,o):
    x=z=0;k=((o.x&o.z).bit_count()+2*o.sign)%4
    for bits,offset in ((o.x,0),(o.z,o.width)):
        while bits:
            bit=bits&-bits;v=b[offset+bit.bit_length()-1];bits^=bit
            k=(k+(v.x&v.z).bit_count()+2*v.sign+2*(z&v.x).bit_count())%4
            x^=v.x;z^=v.z
    d=(k-(x&z).bit_count())%4
    assert d in (0,2)
    return Observable(o.width,x,z,d//2)

import tracemalloc,cProfile,pstats,io
def lazy(p):
    pp=Prepared(p);cache={}
    class Lazy:
        def __getitem__(self,k):
            if k not in cache:
                o=Observable(p.width,1<<k,0) if k<p.width else Observable(p.width,0,1<<(k-p.width))
                cache[k]=propagate(pp.ops,o)
            return cache[k]
    return Lazy(),cache

def run(out):
    rng=random.Random(2026120301);results=[]
    for w in (8,32,128,256):
        for family in ("ghz","random","graph"):
            ops=[("h",0)]+[("cx",0,i) for i in range(1,w)] if family=="ghz" else []
            if family=="random":
                for _ in range(4*w):
                    g=rng.choice(tuple(NAMES));ops.append((g,*rng.sample(range(w),2 if g=="cx" else 1)))
            if family=="graph":
                ops=[("h",i) for i in range(w)]+[op for i in range(w-1) for op in (("h",i+1),("cx",i,i+1),("h",i+1))]
            c=Circuit(w);sc=stim.Circuit();sc.append("I",[w-1])
            for g,*a in ops:getattr(c,g)(*a);sc.append(NAMES[g],a)
            p=c.snapshot()
            # Sparse and dense observables alternate, distinct query workload.
            qs=[Observable(w,1<<rng.randrange(w),0,rng.randrange(2)) if j%2==0 else Observable(w,rng.getrandbits(w),rng.getrandbits(w),rng.randrange(2)) for j in range(2048)]
            st=stim.Tableau.from_circuit(sc).inverse()
            expected=[obs(st(sp(q)),w) for q in qs]
            strategies=("direct","masks","basis","lazy","stim")
            measurements=[]
            for rep in range(3):
                order=list(strategies);rng.shuffle(order)
                for method in order:
                    t=time.perf_counter_ns()
                    if method=="direct":fn=lambda q:image(p,q).image
                    elif method=="masks":
                        pp=Prepared(p);fn=lambda q:propagate(pp.ops,q)
                    elif method=="basis":
                        b=basis(p);fn=lambda q:apply(b,q)
                    elif method=="lazy":
                        lb,cache=lazy(p);fn=lambda q:apply(lb,q)
                    else:
                        tab=stim.Tableau.from_circuit(sc).inverse();fn=lambda q:obs(tab(sp(q)),w)
                    setup=time.perf_counter_ns()-t;elapsed=0;prefix={}
                    for j,q in enumerate(qs,1):
                        t=time.perf_counter_ns();v=fn(q);elapsed+=time.perf_counter_ns()-t
                        assert v==expected[j-1]
                        if j in (1,8,32,128,512,2048):prefix[str(j)]=setup+elapsed
                    measurements.append({"repeat":rep,"method":method,"setup_ns":setup,"total_prefix_ns":prefix})
            # Python allocations only; not native RSS. Isolated from timing.
            mem={}
            for method,fn in (("masks",lambda:Prepared(p)),("basis",lambda:basis(p)),("lazy",lambda:lazy(p))):
                tracemalloc.start();x=fn()
                if method=="lazy":
                    for q in qs:apply(x[0],q)
                mem[method]=tracemalloc.get_traced_memory()[1];tracemalloc.stop()
            s=VerificationSession();session=[]
            plans=[ContractIR(w,(state_eigen("target",observable=q),)) for q in qs[:32]]
            for plan in plans:
                a=verify(p,plan)[0];b=s.evaluate(p,plan,evidence=True)
                assert b.rows[0].verdict==a.status and b.portable_evidence_complete
                session.append(b.rows[0].verdict)
            # Alternate program identity, quota exhaustion, clear.
            other=Circuit(w).x(0).snapshot();pl=plans[0]
            assert s.evaluate(other,pl).rows[0].verdict==verify(other,pl)[0].status
            assert s.evaluate(p,pl,max_work=1).rows[0].verdict=="INCONCLUSIVE"
            s.clear();assert s.evaluate(p,pl).rows[0].verdict==verify(p,pl)[0].status
            med={k:{str(n):statistics.median(x["total_prefix_ns"][str(n)] for x in measurements if x["method"]==k) for n in (1,8,32,128,512,2048)} for k in strategies}
            results.append({"width":w,"family":family,"gates":len(ops),"queries":len(qs),"medians_ns":med,"measurements":measurements,"python_peak_alloc_bytes":mem,"session_evidence":len(session)})
    pr=cProfile.Profile();pr.enable()
    for q in qs[:64]:image(p,q)
    pr.disable();buf=io.StringIO();pstats.Stats(pr,stream=buf).sort_stats("cumulative").print_stats(18)
    report={"schema":"qcontract.parallel-performance/v1","fronts":["F01","F02","F03","F09"],"rows":results,"profile":buf.getvalue(),"scope":"12 workloads, 3 repeats, 2048 query draws each, equal signed images; total includes preparation and query; Python allocation only; shared CI; experimental no SDK edits"}
    Path(out).write_text(json.dumps(report));print(json.dumps({"schema":report["schema"],"rows":[{k:v for k,v in r.items() if k!="measurements"} for r in results]}))
if __name__=="__main__":run(sys.argv[1])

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
def main(out):
    rng=random.Random(2026120201);rows=[]
    for w in (8,32,128,256):
        for family in ("ghz","random"):
            c=Circuit(w);sc=stim.Circuit();sc.append("I",[w-1])
            ops=[("h",0)]+[("cx",0,i) for i in range(1,w)] if family=="ghz" else []
            if family=="random":
                for i in range(4*w):
                    g=rng.choice(tuple(NAMES));ws=rng.sample(range(w),2 if g=="cx" else 1);ops.append((g,*ws))
            for g,*ws in ops:getattr(c,g)(*ws);sc.append(NAMES[g],ws)
            p=c.snapshot()
            def prep(fn):
                t=time.perf_counter_ns();v=fn();return v,time.perf_counter_ns()-t
            b,btime=prep(lambda:basis(p));pp,ptime=prep(lambda:Prepared(p));st,stime=prep(lambda:stim.Tableau.from_circuit(sc).inverse())
            s=VerificationSession();qs=[Observable(w,rng.getrandbits(w),rng.getrandbits(w),rng.randrange(2)) for _ in range(128)]
            samples=[]
            for q in qs:
                plan=ContractIR(w,(state_eigen("target",observable=q),));expected=obs(st(sp(q)),w)
                want="PASS" if expected.x==0 and expected.sign==0 else "FAIL"
                funcs={"direct_image":lambda:image(p,q).image,"prepared_masks":lambda:propagate(pp.ops,q),"basis_prototype":lambda:apply(b,q),"stim_cached":lambda:st(sp(q))}
                row={}
                order=list(funcs);rng.shuffle(order)
                for k in order:
                    t=time.perf_counter_ns();v=funcs[k]();row[k]=time.perf_counter_ns()-t
                    if k=="stim_cached":v=obs(v,w)
                    assert v==expected,(w,family,k)
                t=time.perf_counter_ns();v=s.evaluate(p,plan);row["session"]=time.perf_counter_ns()-t
                assert v.rows[0].verdict==want
                t=time.perf_counter_ns();v=verify(p,plan);row["direct_verify"]=time.perf_counter_ns()-t
                assert v[0].status==want
                samples.append(row)
            assert s.evaluate(p,plan,max_work=1).rows[0].verdict=="INCONCLUSIVE"
            s.clear();assert s.evaluate(p,plan).rows[0].verdict==want
            rows.append({"width":w,"family":family,"gates":len(ops),"distinct_queries":len({(q.x,q.z,q.sign) for q in qs}),"matched":128,"preparation_ns":{"basis":btime,"prepared":ptime,"stim":stime},"median_ns":{k:statistics.median(r[k] for r in samples[1:]) for k in samples[0]},"raw_ns":samples})
    report={"schema":"qcontract.preparation-experiment/v1","matched":sum(x["matched"] for x in rows),"stim":version("stim"),"python":sys.version,"platform":platform.platform(),"rows":rows,"scope":"prototype not production; setup measured once; 128 distinct query draws per workload; stim includes Pauli input conversion, output conversion excluded; session vs direct verify separately; shared CI"}
    Path(out).write_text(json.dumps(report));print(json.dumps({**report,"rows":[{k:v for k,v in r.items() if k!="raw_ns"} for r in rows]}))
if __name__=="__main__":main(sys.argv[1])

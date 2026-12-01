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


import hashlib,tracemalloc
def combine(a,b,phase=0):
    """Signed Pauli product multiplied by i**phase, with Hermiticity check."""
    x=a.x^b.x;z=a.z^b.z
    k=((a.x&a.z).bit_count()+(b.x&b.z).bit_count()+2*(a.sign+b.sign+(a.z&b.x).bit_count())+phase-(x&z).bit_count())%4
    assert k in (0,2)
    return Observable(a.width,x,z,k//2)
def flip(o):return Observable(o.width,o.x,o.z,1-o.sign)
def forward_basis(p):
    """Build U† P U generator images by appending one gate at a time."""
    w=p.width;x=[Observable(w,1<<i,0) for i in range(w)];z=[Observable(w,0,1<<i) for i in range(w)]
    for op in p.operations:
        g=op.gate;a=op.wires[0]
        if g=="h":x[a],z[a]=z[a],x[a]
        elif g=="s":x[a]=combine(x[a],z[a],3)
        elif g=="sdg":x[a]=combine(x[a],z[a],1)
        elif g=="x":z[a]=flip(z[a])
        elif g=="z":x[a]=flip(x[a])
        elif g=="cx":
            b=op.wires[1]
            x[a]=combine(x[a],x[b]);z[b]=combine(z[a],z[b])
        else:raise ValueError("Clifford only")
    return tuple(x+z)
def fast_bytes(p):
    # Experimental only: identical encoding for admitted immutable ProgramIR.
    body=b",".join(b'{"gate":"'+o.gate.encode("ascii")+b'","wires":['+b",".join(str(w).encode("ascii") for w in o.wires)+b']}' for o in p.operations)
    return b'{"operations":['+body+b'],"schema":"qcontract.program/v1","width":'+str(p.width).encode("ascii")+b',"wire_order":"little-endian"}'
def main(out):
    rng=random.Random(2026120417);rows=[];identities=0
    for _ in range(500):
        w=rng.randint(1,64);c=Circuit(w)
        for _ in range(rng.randint(0,100)):
            g=rng.choice(tuple(NAMES) if w>1 else ("h","s","sdg","x","z"));getattr(c,g)(*rng.sample(range(w),2 if g=="cx" else 1))
        p=c.snapshot()
        for q in (p,p.adjoint(),p.then(p.adjoint())):
            assert fast_bytes(q)==q.to_json()
            assert hashlib.sha256(fast_bytes(q)).hexdigest()==q.digest
            identities+=1
    for w in (16,64,192,512,1024):
        for family in ("chain","layered"):
            c=Circuit(w);sc=stim.Circuit();sc.append("I",[w-1])
            ops=[("h",i) for i in range(w)]+[("cx",i,i+1) for i in range(w-1)]
            if family=="layered":
                for _ in range(3*w):
                    g=rng.choice(tuple(NAMES));ops.append((g,*rng.sample(range(w),2 if g=="cx" else 1)))
            for g,*a in ops:getattr(c,g)(*a);sc.append(NAMES[g],a)
            p=c.snapshot();qs=[Observable(w,1<<rng.randrange(w),0,rng.randrange(2)) if i%3 else Observable(w,rng.getrandbits(w),rng.getrandbits(w),rng.randrange(2)) for i in range(512)]
            st=stim.Tableau.from_circuit(sc).inverse();want=[obs(st(sp(q)),w) for q in qs]
            ref=basis(p);candidate=forward_basis(p)
            assert candidate==ref
            samples=[]
            for rep in range(3):
                order=["masks","old_basis","new_basis","stim"];rng.shuffle(order)
                for method in order:
                    t=time.perf_counter_ns()
                    if method=="masks":pp=Prepared(p);fn=lambda q:propagate(pp.ops,q)
                    elif method=="old_basis":b=basis(p);fn=lambda q:apply(b,q)
                    elif method=="new_basis":b=forward_basis(p);fn=lambda q:apply(b,q)
                    else:tab=stim.Tableau.from_circuit(sc).inverse();fn=lambda q:obs(tab(sp(q)),w)
                    prep=time.perf_counter_ns()-t;total=0;prefix={}
                    for j,q in enumerate(qs,1):
                        t=time.perf_counter_ns();v=fn(q);total+=time.perf_counter_ns()-t
                        assert v==want[j-1]
                        if j in (1,8,32,128,512):prefix[str(j)]=prep+total
                    samples.append({"repeat":rep,"method":method,"prep_ns":prep,"total_prefix_ns":prefix})
            hashes=[]
            for _ in range(21):
                t=time.perf_counter_ns();a=p.digest;old=time.perf_counter_ns()-t
                t=time.perf_counter_ns();b=hashlib.sha256(fast_bytes(p)).hexdigest();new=time.perf_counter_ns()-t
                assert a==b;hashes.append({"standard_ns":old,"experimental_ns":new})
            med={m:{str(n):statistics.median(s["total_prefix_ns"][str(n)] for s in samples if s["method"]==m) for n in (1,8,32,128,512)} for m in ("masks","old_basis","new_basis","stim")}
            memory={}
            for name,fn in (("masks",lambda:Prepared(p)),("old_basis",lambda:basis(p)),("new_basis",lambda:forward_basis(p))):
                tracemalloc.start();v=fn();memory[name]=tracemalloc.get_traced_memory()[1];tracemalloc.stop()
            rows.append({"width":w,"family":family,"gates":len(ops),"queries":len(qs),"matched":len(qs),"medians_ns":med,"setup_median_ns":{m:statistics.median(s["prep_ns"] for s in samples if s["method"]==m) for m in med},"python_peak_alloc_bytes":memory,"hash_medians_ns":{k:statistics.median(s[k] for s in hashes) for k in hashes[0]},"measurements":samples,"hash_samples":hashes})
    report={"schema":"qcontract.round3-performance/v1","identity_controls":identities,"queries":sum(r["queries"] for r in rows),"rows":rows,"scope":"held-out chain/layered, 16–1024 wires, 3 repeats, conversions included for Stim, Python allocations only; prototype not integrated; logical quota behavior not changed"}
    Path(out).write_text(json.dumps(report));print(json.dumps({**report,"rows":[{k:v for k,v in r.items() if k not in ("measurements","hash_samples")} for r in rows]}))
if __name__=="__main__":main(sys.argv[1])

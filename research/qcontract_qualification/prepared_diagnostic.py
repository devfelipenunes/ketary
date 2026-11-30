"""Matched query/preparation boundaries on the frozen Clifford candidate.
Research diagnostic only; private prepared kernel is not the public API."""
import argparse,hashlib,json,math,os,platform,random,statistics,sys,time
from pathlib import Path
from qiskit import QuantumCircuit,__version__ as qiskit_version
from qiskit.quantum_info import Clifford,Pauli
from qcontract_v0_preview import Circuit,Observable
from qcontract_v0_preview.wide_clifford import image
from qcontract_v0_preview._next_prepared import Prepared,propagate
from matched_qiskit import label,SHA

def summary(xs):
    s=sorted(xs)
    return dict(p50_ns=statistics.median(s),p95_ns=s[math.ceil(.95*len(s))-1],raw_ns=xs)
def measure(fn):
    t=time.perf_counter_ns();v=fn();return v,time.perf_counter_ns()-t
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("wheel");ap.add_argument("--width",type=int,required=True)
    ap.add_argument("--gates",type=int,required=True);ap.add_argument("--samples",type=int,default=32)
    ap.add_argument("--seeds",type=int,nargs="+",default=[61827,61828,61829])
    ap.add_argument("--cpu",type=int);a=ap.parse_args()
    assert hashlib.sha256(Path(a.wheel).read_bytes()).hexdigest()==SHA
    assert sys.version_info[:2]==(3,12) and qiskit_version=="2.6.2"
    assert 2<=a.width<=1024 and 1<=a.gates<=100000 and a.samples>=8
    assert len(set(a.seeds))==len(a.seeds)
    if a.cpu is not None:os.sched_setaffinity(0,{a.cpu})
    results=[]
    for seed in a.seeds:
        rng=random.Random(seed);n=a.width;c=Circuit(n);q=QuantumCircuit(n)
        for _ in range(a.gates):
            g=rng.choice(("h","s","sdg","x","z","cx"));i=rng.randrange(n)
            wires=(i,(i+1+rng.randrange(n-1))%n) if g=="cx" else (i,)
            c.append(g,*wires);getattr(q,g)(*wires)
        p=c.snapshot()
        preps={"qcontract_prepare":[],"qiskit_prepare":[]}
        builders={"qcontract_prepare":lambda:Prepared(p),"qiskit_prepare":lambda:Clifford(q)}
        built={}
        for _ in range(5):
            order=list(builders);rng.shuffle(order)
            for k in order:
                built[k],dt=measure(builders[k]);preps[k].append(dt)
        pp=built["qcontract_prepare"];cl=built["qiskit_prepare"]
        inputs=[Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2)) for _ in range(8)]
        qis=[Pauli(label(x)) for x in inputs]
        expected=[x.evolve(cl,frame="h").to_label() for x in qis]
        # Timings exclude conversion to text and validation, both inputs already typed.
        routes={"qcontract_direct":lambda i:image(p,inputs[i]).image,
                "qcontract_prepared":lambda i:propagate(pp.ops,inputs[i]),
                "qiskit_prepared":lambda i:qis[i].evolve(cl,frame="h")}
        def out_label(k,v):return v.to_label() if k=="qiskit_prepared" else label(v)
        for i in range(8):
            for k,fn in routes.items():assert out_label(k,fn(i))==expected[i]
        rec=[]
        for j in range(a.samples):
            i=j%8;order=list(routes);rng.shuffle(order);row={"input":i,"order":order}
            for k in order:
                value,dt=measure(lambda:routes[k](i))
                assert out_label(k,value)==expected[i];row[k]=dt
            rec.append(row)
        qtimes={k:summary([r[k] for r in rec]) for k in routes}
        ptimes={k:summary(v) for k,v in preps.items()}
        # Sum of medians is descriptive model, NOT measured batch latency.
        amortized=[]
        for b in (1,8,32,128,1024):
            amortized.append(dict(queries=b,
                qcontract_prepared_est_ns=ptimes["qcontract_prepare"]["p50_ns"]+b*qtimes["qcontract_prepared"]["p50_ns"],
                qiskit_prepared_est_ns=ptimes["qiskit_prepare"]["p50_ns"]+b*qtimes["qiskit_prepared"]["p50_ns"]))
        results.append(dict(seed=seed,width=n,gates=a.gates,oracle_controls=24,paired_samples=len(rec),
                            preparation=ptimes,query=qtimes,amortized_estimate=amortized,records=rec))
    print(json.dumps(dict(status="passed",dedicated_attested=False,python=sys.version,qiskit=qiskit_version,
        platform=platform.platform(),affinity=sorted(os.sched_getaffinity(0)),load=os.getloadavg(),rows=results,
        scope="Matched typed inputs; output conversion/validation excluded. Direct image includes admission/digest; private prepared kernel excludes them. Prepared QContract precomputes masks, Qiskit compiles a Clifford tableau. Preparation starts from already-built typed circuits. No full-contract or dedicated benchmark claim."),indent=2))
if __name__=="__main__":main()

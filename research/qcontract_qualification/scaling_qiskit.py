"""Paired Clifford-image diagnostic; never claims dedicated host attestation."""
import argparse,hashlib,json,os,platform,random,statistics,sys,time
from pathlib import Path
from qiskit import QuantumCircuit,__version__ as qiskit_version
from qiskit.quantum_info import Clifford,Pauli
from qcontract_v0_preview import Circuit,Observable
from qcontract_v0_preview.wide_clifford import image
from matched_qiskit import label,SHA

def stats(xs):
    s=sorted(xs)
    return dict(p50_ns=statistics.median(s),p95_ns=s[min(len(s)-1,(95*len(s)+99)//100-1)],raw_ns=xs)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("wheel");ap.add_argument("--width",type=int,required=True)
    ap.add_argument("--gates",type=int,required=True);ap.add_argument("--samples",type=int,default=40)
    ap.add_argument("--seeds",type=int,nargs="+",default=[61827,61828,61829]);ap.add_argument("--cpu",type=int)
    args=ap.parse_args()
    assert hashlib.sha256(Path(args.wheel).read_bytes()).hexdigest()==SHA
    assert sys.version_info[:2]==(3,12) and qiskit_version=="2.6.2"
    assert 2<=args.width<=1024 and 1<=args.gates<=100000 and args.samples>=8
    assert len(set(args.seeds))==len(args.seeds)
    if args.cpu is not None:os.sched_setaffinity(0,{args.cpu})
    rows=[]
    for seed in args.seeds:
        rng=random.Random(seed);n=args.width
        c=Circuit(n);q=QuantumCircuit(n)
        for _ in range(args.gates):
            g=rng.choice(("h","s","sdg","x","z","cx"));i=rng.randrange(n)
            wires=(i,(i+1+rng.randrange(n-1))%n) if g=="cx" else (i,)
            c.append(g,*wires);getattr(q,g)(*wires)
        p=c.snapshot()
        t=time.perf_counter_ns();cl=Clifford(q);prep=time.perf_counter_ns()-t
        inputs=[Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2)) for _ in range(8)]
        # Identical input and output representation in the timed region.
        encoded=[label(a) for a in inputs]
        expected=[Pauli(x).evolve(cl,frame="h").to_label() for x in encoded]
        def direct(i):return label(image(p,inputs[i]).image)
        def cold(i):return Pauli(encoded[i]).evolve(Clifford(q),frame="h").to_label()
        def warm(i):return Pauli(encoded[i]).evolve(cl,frame="h").to_label()
        routes={"qcontract_direct":direct,"qiskit_cold":cold,"qiskit_prepared":warm}
        for i in range(8):
            for fn in routes.values():assert fn(i)==expected[i]
        records=[]
        for k in range(args.samples):
            i=k%8;order=list(routes);rng.shuffle(order);row={"input":i,"order":order}
            for route in order:
                t=time.perf_counter_ns();out=routes[route](i);dt=time.perf_counter_ns()-t
                assert out==expected[i];row[route]=dt
            records.append(row)
        timings={k:stats([r[k] for r in records]) for k in routes}
        ratios={k:statistics.median(r[k]/max(1,r["qcontract_direct"]) for r in records) for k in ("qiskit_cold","qiskit_prepared")}
        rows.append(dict(seed=seed,width=n,gates=args.gates,preparation_ns=prep,
            oracle_controls=24,paired_samples=len(records),timings=timings,paired_median_ratios=ratios,records=records))
    print(json.dumps(dict(status="passed",dedicated_attested=False,python=sys.version,qiskit=qiskit_version,
        platform=platform.platform(),affinity=sorted(os.sched_getaffinity(0)),load=os.getloadavg(),
        rows=rows,scope="Shared-runner signed image microbenchmark. Input objects prebuilt for QContract; Qiskit parses label inside timing. Not full contract, evidence, or dedicated comparison."),indent=2))
if __name__=="__main__":main()

"""Matched signed-Pauli image comparison. Diagnostic unless host attested separately."""
import argparse,hashlib,json,os,platform,random,statistics,sys,time
from pathlib import Path
from qiskit import QuantumCircuit,__version__ as qiskit_version
from qiskit.quantum_info import Clifford,Pauli
from qcontract_v0_preview import Circuit,Observable
from qcontract_v0_preview.wide_clifford import image

SHA='fa61c323c3edf76599324abb2fb8226c601ac120d10c3145492f8c53ddf30dbe'
def label(a):
    return ('-' if a.sign else '')+''.join('IXZY'[((a.x>>i)&1)+2*((a.z>>i)&1)] for i in reversed(range(a.width)))
def p95(a):
    v=sorted(a);return v[min(len(v)-1,int(.95*len(v)))]
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('wheel');ap.add_argument('--samples',type=int,default=5);ap.add_argument('--cpu',type=int)
    ap.add_argument('--widths',type=int,nargs='+',default=[8,64]);ap.add_argument('--gates',type=int,default=128)
    ap.add_argument('--diagnostic',action='store_true');args=ap.parse_args()
    assert hashlib.sha256(Path(args.wheel).read_bytes()).hexdigest()==SHA
    assert sys.version_info[:2]==(3,12) and qiskit_version=='2.6.2'
    assert args.samples>=5 and 1<=args.gates<=100000
    if not args.diagnostic:assert args.cpu is not None and args.samples>=100
    if args.cpu is not None:os.sched_setaffinity(0,{args.cpu})
    rng=random.Random(61827);rows=[]
    for n in args.widths:
        assert 2<=n<=1024
        c=Circuit(n);q=QuantumCircuit(n)
        for _ in range(args.gates):
            g=rng.choice(('h','s','sdg','x','z','cx'));i=rng.randrange(n)
            wires=(i,(i+1+rng.randrange(n-1))%n) if g=='cx' else (i,)
            c.append(g,*wires);getattr(q,g)(*wires)
        p=c.snapshot();cl=Clifford(q)
        observables=[Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2)) for _ in range(8)]
        for a in observables:
            ref=Pauli(label(a)).evolve(cl,frame='h').to_label()
            assert label(image(p,a).image)==ref
        def contract(a):return label(image(p,a).image)
        def cold(a):return Pauli(label(a)).evolve(Clifford(q),frame='h').to_label()
        def warm(a):return Pauli(label(a)).evolve(cl,frame='h').to_label()
        routes={'qcontract_direct':contract,'qiskit_cold_clifford':cold,'qiskit_prepared_clifford':warm}
        timings={k:[] for k in routes}
        for fn in routes.values():fn(observables[0])
        for rep in range(args.samples):
            order=list(routes);rng.shuffle(order);a=observables[rep%len(observables)]
            expected=warm(a)
            for k in order:
                t=time.perf_counter_ns();result=routes[k](a);elapsed=time.perf_counter_ns()-t
                assert result==expected
                timings[k].append(elapsed)
        rows.append(dict(width=n,gates=args.gates,matched_observables=8,
            timings={k:dict(p50_ns=statistics.median(v),p95_ns=p95(v),raw_ns=v) for k,v in timings.items()}))
    print(json.dumps(dict(status='passed',diagnostic=args.diagnostic,dedicated_attested=False,python=sys.version,
        qiskit=qiskit_version,platform=platform.platform(),affinity=sorted(os.sched_getaffinity(0)),
        load=os.getloadavg(),samples=args.samples,rows=rows,
        scope='Same signed Clifford image, not full contract, evidence, session, hardware or superiority claim; Qiskit prepared tableau cost excluded from warm route'),indent=2))
if __name__=='__main__':main()

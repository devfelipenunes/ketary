"""Contract/session qualification on an exact frozen wheel, no runtime changes."""
import argparse,gc,hashlib,json,math,os,platform,random,resource,statistics,sys,time,tracemalloc
from pathlib import Path
from qiskit import QuantumCircuit,__version__ as qiskit_version
from qiskit.quantum_info import Clifford,Pauli
from qcontract_v0_preview import Circuit,Observable,transition,state_eigen,verify
from qcontract_v0_preview.contracts import ContractIR
from qcontract_v0_preview.next_session import VerificationSession
from qcontract_v0_preview.portable_report import check_report
from qcontract_v0_preview.wide_clifford import admit
from qcontract_v0_preview._next_prepared import Prepared,propagate
from matched_qiskit import SHA,label

def stats(v):
    s=sorted(v);return dict(p50_ns=statistics.median(s),p95_ns=s[math.ceil(.95*len(s))-1],raw_ns=v)
def timed(fn):
    t=time.perf_counter_ns();v=fn();return v,time.perf_counter_ns()-t
def memory(fn):
    gc.collect();tracemalloc.start()
    try:
        v=fn();current,peak=tracemalloc.get_traced_memory()
        return v,dict(retained_python_bytes=current,peak_python_bytes=peak)
    finally:tracemalloc.stop()
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("wheel");ap.add_argument("--width",type=int,required=True)
    ap.add_argument("--gates",type=int,required=True);ap.add_argument("--samples",type=int,default=12)
    ap.add_argument("--seeds",type=int,nargs="+",default=[61827,61828,61829]);ap.add_argument("--cpu",type=int)
    a=ap.parse_args()
    assert hashlib.sha256(Path(a.wheel).read_bytes()).hexdigest()==SHA
    assert sys.version_info[:2]==(3,12) and qiskit_version=="2.6.2"
    assert 2<=a.width<=1024 and 1<=a.gates<=1024 and a.samples>=8
    assert len(set(a.seeds))==len(a.seeds)
    if a.cpu is not None:os.sched_setaffinity(0,{a.cpu})
    results=[]
    for seed in a.seeds:
        rng=random.Random(seed);n=a.width;c=Circuit(n);q=QuantumCircuit(n)
        for _ in range(a.gates):
            g=rng.choice(("h","s","sdg","x","z","cx"));i=rng.randrange(n)
            wires=(i,(i+1+rng.randrange(n-1))%n) if g=="cx" else (i,)
            c.append(g,*wires);getattr(q,g)(*wires)
        p=c.snapshot();cl=Clifford(q);pp=Prepared(p)
        obs=[Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2)) for _ in range(64)]
        qis=[Pauli(label(x)) for x in obs]
        expected_images=[x.evolve(cl,frame="h").to_label() for x in qis]
        claims=[];expected=[]
        for i,(after,im) in enumerate(zip(obs,expected_images)):
            before=Observable.from_label(im)
            if i%4==0:
                # A mixed StateEigen claim: the zero state is a +1 eigenstate only for positive Z strings.
                claims.append(state_eigen(f"claim-{i}",observable=after))
                expected.append("PASS" if before.x==0 and before.sign==0 else "FAIL")
            else:
                if i%4==2:before=Observable(n,before.x,before.z,before.sign^1)
                claims.append(transition(f"claim-{i}",before=before,after=after))
                expected.append("FAIL" if i%4==2 else "PASS")
        # Qiskit mathematical baseline computes the same predicate, but no SDK report or evidence.
        def qbaseline(k):
            out=[]
            for i in range(k):
                x=Observable.from_label(qis[i].evolve(cl,frame="h").to_label());claim=claims[i]
                ok=x==claim.before if claim.domain=="transition" else x.x==0 and x.sign==0
                out.append("PASS" if ok else "FAIL")
            return tuple(out)
        parts={k:[] for k in ("admission","program_digest","contract_digest","prepared_kernel")}
        plan64=ContractIR(n,tuple(claims))
        component={"admission":lambda:admit(p,obs[0],2_000_000),"program_digest":lambda:p.digest,
                   "contract_digest":lambda:plan64.digest,"prepared_kernel":lambda:propagate(pp.ops,obs[0])}
        for _ in range(a.samples):
            order=list(component);rng.shuffle(order)
            for k in order:
                _,dt=timed(component[k]);parts[k].append(dt)
        batches=[];controls=0
        for k in (1,8,32,64):
            plan=ContractIR(n,tuple(claims[:k]));want=tuple(expected[:k]);session=VerificationSession()
            def legacy():return verify(p,plan)
            def cold():return VerificationSession().evaluate(p,plan)
            def warm():return session.evaluate(p,plan)
            def oracle():return qbaseline(k)
            funcs={"legacy":legacy,"session_cold":cold,"session_warm":warm,"qiskit_predicate":oracle}
            def check(route,v):
                if route=="qiskit_predicate":actual=v
                elif route=="legacy":
                    actual=tuple(x.status for x in v)
                    assert all(x.logical_work==a.gates for x in v)
                else:
                    actual=tuple(x.verdict for x in v.rows)
                    assert v.program_digest==p.digest and v.contract_digest==plan.digest
                    assert all(x.logical_work==a.gates and x.route=="wide-clifford" for x in v.rows)
                assert actual==want,(route,actual,want)
            for route,fn in funcs.items():check(route,fn());controls+=1
            rec=[]
            for _ in range(a.samples):
                order=list(funcs);rng.shuffle(order);row={"order":order}
                for route in order:
                    v,dt=timed(funcs[route]);check(route,v);row[route]=dt
                rec.append(row)
            mem={}
            for route,fn in funcs.items():
                v,m=memory(fn);check(route,v);mem[route]=m;controls+=1
            # Evidence measured separately, at bounded sizes only. Verify all PASS and FAIL certificates.
            evidence=None
            if k in (1,8):
                times=[]
                for _ in range(3):
                    v,dt=timed(lambda:session.evaluate(p,plan,evidence=True));times.append(dt);check("session_warm",v)
                    assert v.wide_evidence is not None and v.portable_evidence_complete
                    rr=check_report(p,plan,v.wide_evidence)
                    assert rr.status=="valid" and tuple(x.verdict for x in rr.rows)==want
                    controls+=1
                evidence=dict(timing=stats(times),bytes=len(v.wide_evidence),status=rr.status)
            batches.append(dict(claims=k,expected=list(want),timing={route:stats([r[route] for r in rec]) for route in funcs},
                                records=rec,python_memory=mem,evidence=evidence))
        # Negative/operational controls; do not confuse exhausted with wrong mathematics.
        s=VerificationSession();plan=ContractIR(n,tuple(claims[:8]))
        assert all(x.verdict=="INCONCLUSIVE" for x in s.evaluate(p,plan,max_work=7).rows)
        assert tuple(x.verdict for x in s.evaluate(p,plan).rows)==tuple(expected[:8])
        p2=Circuit(n).x(0).snapshot()
        plan2=ContractIR(n,(transition("switch",before=Observable.from_label("I"*(n-1)+"X"),after=Observable.from_label("I"*(n-1)+"X")),))
        assert s.evaluate(p2,plan2).rows[0].verdict=="PASS"
        assert tuple(x.verdict for x in s.evaluate(p,plan).rows)==tuple(expected[:8])
        s.clear()
        assert tuple(x.verdict for x in s.evaluate(p,plan).rows)==tuple(expected[:8])
        results.append(dict(seed=seed,width=n,gates=a.gates,components={k:stats(v) for k,v in parts.items()},
                            batches=batches,preflight_and_memory_and_evidence_controls=controls,operational_controls=5))
    print(json.dumps(dict(status="passed",dedicated_attested=False,python=sys.version,qiskit=qiskit_version,
        platform=platform.platform(),affinity=sorted(os.sched_getaffinity(0)),load=os.getloadavg(),
        rss_highwater_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,rows=results,
        scope="Measured typed Clifford Transition/StateEigen contracts, not all ten domains. Qiskit predicate excludes report/evidence; no equivalent SDK guarantee. tracemalloc excludes native allocations; process RSS is aggregate high water, not per route. Shared CI only. Component timings overlap and are not additive."),indent=2))
if __name__=="__main__":main()

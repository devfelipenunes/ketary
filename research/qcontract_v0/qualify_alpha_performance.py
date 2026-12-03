"""Installed Python 3.12 parity and diagnostic performance for the Alpha candidate.
No timing assertion on shared CI. The frozen reference module is loaded under
an isolated module name but uses the same unchanged typed models.
"""
import concurrent.futures as cf
import hashlib, importlib.util, json, os, pathlib, platform, random, statistics, sys, time, tracemalloc
from qcontract import portable_clifford as current
from qcontract.models import Observable, Operation, ProgramIR, canonical
from qcontract.contracts import Claim
from qcontract.wide_clifford import image
from qiskit import QuantumCircuit
from qiskit.quantum_info import Clifford, Pauli
GATES=("h","s","sdg","x","z","cx")

def load_reference(path):
    spec=importlib.util.spec_from_file_location("qcontract._performance_reference",path)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    return module

def result(r):return (r.status,r.verdict,r.checked_steps)
def label(o):
    return ("-" if o.sign else "")+"".join("IZXY"[2*(o.x>>i&1)+(o.z>>i&1)] for i in reversed(range(o.width)))
def make(rng,n,d):
    return ProgramIR(n,tuple(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))) for g in [rng.choice(GATES) for _ in range(d)]))
def sample(routes,seed,reps=9):
    rng=random.Random(seed);values={k:[] for k in routes}
    for f in routes.values():f()
    for _ in range(reps):
        order=list(routes);rng.shuffle(order)
        for k in order:
            t=time.perf_counter_ns();routes[k]();values[k].append(time.perf_counter_ns()-t)
    def pct(v,p):return sorted(v)[min(len(v)-1, int((len(v)-1)*p+0.999999))]
    return {k:{"samples_ns":v,"p50_ns":statistics.median(v),"p95_ns":pct(v,.95),"p99_ns":pct(v,.99)} for k,v in values.items()}
def allocations(f):
    tracemalloc.start()
    try:f();_,peak=tracemalloc.get_traced_memory();return peak
    finally:tracemalloc.stop()
def job(args):
    p,c,raw=args
    return result(current.replay(p,c,raw))
def binary_probe(raw,n):
    # Research-only trace payload. No identity, schema or verifier semantics.
    # Compare round trip and byte length, never accept it as evidence.
    rows=json.loads(raw)["trace"];size=(n+7)//8
    packed=b"".join(x.to_bytes(size,"little")+z.to_bytes(size,"little")+bytes([s]) for x,z,s in rows)
    rebuilt=[[int.from_bytes(packed[i:i+size],"little"),int.from_bytes(packed[i+size:i+2*size],"little"),packed[i+2*size]] for i in range(0,len(packed),2*size+1)]
    assert rebuilt==rows
    return {"json_trace_bytes":len(canonical(rows)),"binary_trace_bytes":len(packed),"rows":len(rows),"scope":"payload only; not an evidence format"}
def main():
    refpath,out=map(pathlib.Path,sys.argv[1:])
    ref=load_reference(refpath);rng=random.Random(807)
    checks=0;negative=0
    for g in GATES:
        n=2 if g=="cx" else 1;op=Operation(g,tuple(range(n)))
        for x in range(2**n):
            for z in range(2**n):
                for s in (0,1):
                    a=Observable(n,x,z,s);assert ref.independent_step(a,op)==current.independent_step(a,op);checks+=1
    for n in (2,8,64,128,256,512,1024):
        for _ in range(1000):
            g=rng.choice(GATES);op=Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1)))
            a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2))
            assert ref.independent_step(a,op)==current.independent_step(a,op);checks+=1
    # P07 immutable six-entry table cache, exact baseline values and bounded storage.
    current._local_table.cache_clear()
    for g in GATES:
        assert current._local_table(g)==ref._local_table(g)
        assert current._local_table(g)==ref._local_table(g)
    cache=current._local_table.cache_info()._asdict();assert cache["currsize"]==6 and cache["hits"]==6
    rows=[];batch=[];competition=[];parallel_payload=None
    for n,d in ((8,100),(64,1000),(128,1000),(256,1000),(512,4096),(1024,4096)):
        p=make(rng,n,d);a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),0);b=image(p,a).image
        c=Claim("perf","transition",a,b);raw=current.produce(p,c)
        assert raw==ref.produce(p,c)
        for r,budget,want in ((raw,2_000_000,"valid"),(raw+b" ",2_000_000,"invalid"),(raw,d-1,"exhausted"),(raw.replace(b'"PASS"',b'"FAIL"'),2_000_000,"invalid")):
            assert result(ref.replay(p,c,r,max_work=budget))==result(current.replay(p,c,r,max_work=budget))
            assert current.replay(p,c,r,max_work=budget).status==want;negative+=1
        routes={"reference":lambda:ref.replay(p,c,raw),"candidate":lambda:current.replay(p,c,raw),
                "produce":lambda:current.produce(p,c),
                "end_to_end":lambda:current.replay(p,c,current.produce(p,c))}
        timing=sample(routes,807+n)
        rows.append({"width":n,"gates":d,"certificate_bytes":len(raw),"timing":timing,
                     "python_allocation_peak":{k:allocations(f) for k,f in routes.items()},
                     "binary_probe":binary_probe(raw,n)})
        # P05 and P09: exactly equal signed Pauli images, not certificate guarantees.
        circuit=QuantumCircuit(n)
        for op in p.operations:getattr(circuit,op.gate)(*op.wires)
        cl=Clifford(circuit);pauli=Pauli(label(a))
        target=pauli.evolve(cl,frame="h").to_label()
        assert Observable.from_label(target)==b
        def independent_image():
            x=a
            for op in reversed(p.operations):x=current.independent_step(x,op)
            return x
        assert independent_image()==b
        competition.append({"width":n,"gates":d,"scope":"prepared signed Pauli image; Qiskit Clifford setup excluded; no certificate comparison",
                            "timing":sample({"qcontract_image":independent_image,"qiskit_image":lambda:pauli.evolve(cl,frame="h")},n,5)})
        for count in (1,10,64):
            afters=tuple(Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2)) for _ in range(count))
            expected=ref._table_replay_admitted(p,afters)
            assert current._table_replay_admitted(p,afters)==expected
            batch.append({"width":n,"gates":d,"claims":count,"timing":sample({"reference":lambda:ref._table_replay_admitted(p,afters),"candidate":lambda:current._table_replay_admitted(p,afters)},n+count,3)})
        if n==64:parallel_payload=(p,c,raw)
    # P06 bounded external parallelism, includes pool startup/shutdown and serialization.
    payloads=[parallel_payload]*32;expected=[job(x) for x in payloads];parallel=[]
    for workers in (1,2,4,8,16):
        for name,executor in (("threads",cf.ThreadPoolExecutor),("processes",cf.ProcessPoolExecutor)):
            t=time.perf_counter_ns()
            with executor(max_workers=workers) as pool:got=list(pool.map(job,payloads))
            elapsed=time.perf_counter_ns()-t;assert got==expected
            parallel.append({"workers":workers,"mode":name,"requests":len(payloads),"elapsed_ns":elapsed,"requests_per_second":len(payloads)*1e9/elapsed})
    report={"scope":"Installed Alpha candidate, shared CI diagnostics; p95/p99 are empirical with small samples; no release authorization",
            "reference_commit":"73b6d2f38a6e743619a7c79f41ef3c7d13b97988",
            "reference_source_sha256":hashlib.sha256(refpath.read_bytes()).hexdigest(),
            "candidate_source_sha256":hashlib.sha256(pathlib.Path(current.__file__).read_bytes()).hexdigest(),
            "environment":{"python":sys.version,"platform":platform.platform(),"cpus":os.cpu_count()},
            "step_cases":checks,"replay_controls":negative,"cache":cache,"rows":rows,"batch":batch,"parallel":parallel,"competition":competition,
            "limits":"Binary trace only prototype. MQT circuit-equivalence task not comparable to signed-image replay; Stim and compiler flag experiments separately pending. No new package dependency."}
    out.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print({"step_cases":checks,"replay_controls":negative,"rows":len(rows),"batch":len(batch),"parallel":len(parallel),"competition":len(competition)})
if __name__=="__main__":main()

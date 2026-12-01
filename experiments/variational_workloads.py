"""Recheck application bottlenecks on candidate variational module.
No changes to frozen workload definitions. All claims numerical, not proofs.
"""
import itertools,json,math,random,resource,statistics,sys,time,tracemalloc
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from qiskit.circuit.library import RXGate,RYGate,RZGate
from qiskit.quantum_info import Operator
from qcontract import Circuit,Observable
from qcontract.models import Operation
from qcontract.qiskit_adapter import to_qiskit
from qcontract.execution_policy import execute,ExecutionPolicy
from qcontract.variational import RotationLibrary,Rotation,ParameterizedCircuit,minimize_grid,numerical_objective
import runpy
A=runpy.run_path(str(Path(__file__).with_name("application_suite.py")))
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def phase_norm(u,v):
    a=u/np.sqrt(np.linalg.det(u));b=v/np.sqrt(np.linalg.det(v))
    return float(min(np.linalg.norm(a-b,2),np.linalg.norm(a+b,2)))
def lookup_control(lib):
    # Same library entries, reference and optimized searches interleaved.
    # Warm requests vary tolerance to ensure cache does not retain acceptance.
    from qcontract.variational import _distance,_nearest_index
    rng=random.Random(129)
    def ref(a,b):
        return min(math.sqrt(sum((x-y)**2 for x,y in zip(a,b))),
                   math.sqrt(sum((x+y)**2 for x,y in zip(a,b))))
    rows=[]
    for axis in "xyz":
        for angle in [rng.uniform(-math.pi,math.pi) for _ in range(12)]:
            a=math.remainder(angle,2*math.pi)/2
            q=[math.cos(a),0.,0.,0.];q["xyz".index(axis)+1]=math.sin(a)
            target=tuple(q)
            start=time.perf_counter_ns()
            expected,_,word=min((ref(p,target),len(w),w) for p,w in lib._entries)
            baseline=time.perf_counter_ns()-start
            start=time.perf_counter_ns()
            linear=min((_distance(p,target),len(w),w) for p,w in lib._entries)
            linear_ns=time.perf_counter_ns()-start
            require(linear==(expected,len(word),word),"linear reference drift")
            indexed,visited=_nearest_index(lib._index,target)
            require(indexed==linear,"indexed nearest drift")
            start=time.perf_counter_ns()
            r=lib.synthesize(axis,angle,tolerance=.1)
            cold=time.perf_counter_ns()-start
            require(r.estimated_error==expected and tuple(o.gate for o in r.program.operations)==word,"lookup choice drift")
            warm=[]
            for tol in (.001,.1,.05,.001,.1):
                start=time.perf_counter_ns();v=lib.synthesize(axis,angle,tolerance=tol);warm.append(time.perf_counter_ns()-start)
                require(v.program==r.program and v.estimated_error==expected and v.within_tolerance==(expected<=tol),"cached tolerance drift")
            rows.append(dict(axis=axis,angle=angle,estimated_error=expected,reference_ns=baseline,linear_ns=linear_ns,cold_ns=cold,warm_ns=warm,visited=visited,library_size=lib.size))
    return dict(rows=rows,median_linear_speedup=statistics.median(r["linear_ns"]/r["cold_ns"] for r in rows),median_visited=statistics.median(r["visited"] for r in rows),median_cold_speedup=statistics.median(r["reference_ns"]/r["cold_ns"] for r in rows),median_warm_speedup=statistics.median(r["reference_ns"]/statistics.median(r["warm_ns"]) for r in rows),scope="same entries and exact selected word/error, sequential shared CI; warm cache hit, not novel-target speedup")

def prepare():
    t=time.perf_counter_ns()
    lib=RotationLibrary(max_depth=20,max_states=32768)
    prep=time.perf_counter_ns()-t;rows=[];maps={}
    for axis,G in zip("xyz",(RXGate,RYGate,RZGate)):
        for k in range(16):
            angle=k*math.pi/8;t=time.perf_counter_ns()
            r=lib.synthesize(axis,angle,tolerance=.10)
            elapsed=time.perf_counter_ns()-t
            error=phase_norm(Operator(G(angle)).data,Operator(to_qiskit(r.program)).data)
            require(abs(error-r.estimated_error)<1e-9,"synthesis estimate disagrees with independent matrix")
            require(r.within_tolerance==(error<=.10),"tolerance classification")
            rows.append(dict(axis=axis,k=k,angle=angle,estimate=r.estimated_error,independent_error=error,accepted=r.within_tolerance,gates=len(r.program.operations),elapsed_ns=elapsed))
            if r.within_tolerance:maps[axis,k]=r.require().program
    return lib,maps,dict(states=lib.size,prepare_ns=prep,rotations=rows,lookup_control=lookup_control(lib))
def paired(n,ops):
    a=A["qiskit_state"](n,ops);b=A["qc_state"](n,ops);c=A["oracle"](n,ops)
    delta=float(max(np.max(abs(a-c)),np.max(abs(b-c))))
    require(delta<1e-9,"state disagreement")
    return delta
def qaoa():
    rows=[]
    for n,edges in ((4,[(0,1),(1,2),(2,3),(3,0),(0,2)]),(6,[(i,(i+1)%6) for i in range(6)]+[(0,3),(1,4),(2,5)])):
        cost=np.array([sum(((i>>a)&1)!=((i>>b)&1) for a,b in edges) for i in range(1<<n)])
        def ops(p):
            seq=[("h",(i,)) for i in range(n)]
            for l in range(2):
                gamma,beta=p[2*l:2*l+2]
                for a,b in edges:seq += [("cx",(a,b))]+A["rz"](-gamma,b)+[("cx",(a,b))]
                for w in range(n):seq += A["rx"](beta,w)
            return seq
        def score(p):return -float(np.dot(abs(A["qc_state"](n,ops(p)))**2,cost))
        t=time.perf_counter_ns();r=minimize_grid(score,4,levels=8,max_evaluations=4096);elapsed=time.perf_counter_ns()-t
        require(r.complete,"grid incomplete")
        selected=ops(r.parameters)
        delta=paired(n,selected)
        qiskit_cut=float(np.dot(abs(A["qiskit_state"](n,selected))**2,cost))
        require(abs(qiskit_cut+r.loss)<1e-9,"selected circuit objective")
        rows.append(dict(width=n,parameters=r.parameters,expected_cut=-r.loss,ratio=-r.loss/max(cost),qiskit_selected_cut=qiskit_cut,oracle_delta=delta,evaluations=r.evaluations,elapsed_ns=elapsed,trace=r.trace))
    return dict(rows=rows)
def chemistry(input_dir):
    lib,maps,details=prepare()
    source=json.loads((input_dir/"application-results.json").read_text())
    valid=tuple(k for k in range(16) if ("y",k) in maps)
    require(all(k in valid for k in range(0,16,2)),"coarse angles unavailable")
    rows=[]
    for row in source["rows"]:
        mat=np.array(row["matrix_ha"])
        def ops(p):
            c=Circuit(2)
            for j,k in enumerate(p):
                if j==2:c.cx(0,1)
                c.extend(maps["y",valid[k]],wires=(j%2,))
            return [(o.gate,o.wires) for o in c.snapshot().operations]
        def score(p):
            s=A["qc_state"](2,ops(p));return float(np.vdot(s,mat@s).real)
        t=time.perf_counter_ns()
        r=minimize_grid(score,4,levels=len(valid),max_evaluations=min(len(valid)**4,8192),seed=42)
        # A truncated new search must not discard the old admitted solution.
        old=tuple(valid.index(2*k) for k in row["discrete"]["qcontract"]["parameters"])
        selected=min(((r.loss,r.parameters),(score(old),old)),key=lambda x:x[0])
        elapsed=time.perf_counter_ns()-t
        delta=paired(2,ops(selected[1]));s=A["qiskit_state"](2,ops(selected[1]));q=float(np.vdot(s,mat@s).real)
        require(abs(q-selected[0])<1e-9,"chemistry energy mismatch")
        error=selected[0]-row["casci_ha"]
        require(error>=-1e-8,"variational bound")
        rows.append(dict(distance_angstrom=row["distance_angstrom"],old_error_ha=row["discrete"]["qcontract"]["error_ha"],new_error_ha=error,selected_angles_pi_over_8=[valid[k] for k in selected[1]],qiskit_energy_ha=q,oracle_delta=delta,complete=r.complete,evaluations=r.evaluations,elapsed_ns=elapsed,trace=r.trace))
    return dict(synthesis=details,admitted_y_angles_pi_over_8=valid,rows=rows,scope="post-hoc approximate rotation library; truncated grid plus old incumbent; selected circuits replayed on both SDKs, not optimizer wall-time parity")
def training():
    # Train a parameter for a held-out state-probability task. Nonzero optimum.
    # This is a deliberately small calibration, not a claim of ML advantage.
    lib=RotationLibrary(max_depth=8,max_states=2048)
    template=ParameterizedCircuit(1,1,(Rotation("y",0,0),))
    train=np.array([.72,.76,.78,.74,.75,.77]);test=np.array([.73,.79,.71,.76])
    obs=Observable.from_label("Z")
    def prob(s):return (1-s.expectation(obs))/2
    objective=numerical_objective(template,lib,lambda s:float(np.mean((prob(s)-train)**2)),policy=ExecutionPolicy(backend="dense",max_support=2,max_work=1000),tolerance=1e-10)
    # Optimize over exact supported pi/4 angles, making quantization explicit.
    def loss(x):return objective([int(round(float(x[0])))%8*math.pi/4])
    r=minimize(loss,[2.],method="Powell",bounds=[(0,7)],options={"maxfev":64})
    grid=minimize_grid(lambda p:loss(p),1,levels=8,max_evaluations=8)
    index=int(round(float(r.x[0])))%8
    bound=template.bind([index*math.pi/4],lib,tolerance=1e-10)
    ops=[(o.gate,o.wires) for o in bound.program.operations]
    delta=paired(1,ops);state,_=execute(bound.program,ExecutionPolicy(backend="dense",max_support=2,max_work=1000))
    pred=prob(state);initial=loss([0])
    return dict(scipy=dict(parameters=[index],train_loss=loss([index]),test_loss=float(np.mean((pred-test)**2)),evaluations=int(r.nfev),success=bool(r.success)),grid=dict(parameters=grid.parameters,train_loss=grid.loss,evaluations=grid.evaluations),initial_train_loss=initial,oracle_delta=delta,scope="scalar probability fitting; explicit coarse parameter quantization, not full QNN training")
def memory():
    rows=[]
    for n in (2,4,6,8,10,12):
        rng=random.Random(42+n)
        ops=[("h",(i,)) for i in range(n)]
        for _ in range(32):
            a,b=rng.sample(range(n),2);ops.extend([("cx",(a,b)),("t",(a,)),("h",(b,))])
        delta=paired(n,ops)
        for name,fn in A["ROUTES"].items():
            samples=[]
            for _ in range(3):
                tracemalloc.start();start=time.perf_counter_ns();state=fn(n,ops)
                elapsed=time.perf_counter_ns()-start;_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
                samples.append(dict(elapsed_ns=elapsed,python_peak_bytes=peak))
            rows.append(dict(width=n,gates=len(ops),route=name,oracle_delta=delta,samples=samples,median_ns=statistics.median(s["elapsed_ns"] for s in samples),median_python_peak_bytes=statistics.median(s["python_peak_bytes"] for s in samples)))
    return dict(rows=rows,scope="tracemalloc Python-managed allocations only; timing includes profiler overhead, excludes native allocations; not total RSS or general simulator performance")
def main():
    task,out,inputs=sys.argv[1:]
    result={"qaoa":qaoa,"chemistry":lambda:chemistry(Path(inputs)),"training":training,"memory":memory}[task]()
    result.update(schema="qcontract.variational-workloads/v1",task=task)
    Path(out).write_text(json.dumps(result,indent=2)+"\n")
    def compact(v):
        if isinstance(v,dict):return {k:compact(x) for k,x in v.items() if k not in ("trace","rotations","samples")}
        if isinstance(v,list):return [compact(x) for x in v]
        return v
    print(json.dumps(compact(result)))
if __name__=="__main__":main()

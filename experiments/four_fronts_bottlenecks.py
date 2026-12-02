"""Follow-up controls; no SDK changes or default changes.
All optimization and execution measurements use actual installed wheels.
"""
import itertools,json,math,random,statistics,sys,time,runpy
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector,Operator
from qiskit.circuit.library import RXGate,RYGate,RZGate
from qcontract import Circuit
from qcontract.models import Operation,ProgramIR
from qcontract.qiskit_adapter import to_qiskit
from qcontract.execution_policy import execute,ExecutionPolicy
from qcontract.variational import RotationLibrary,_mul,_canonical,_nearest_index,_distance
A=runpy.run_path(str(Path(__file__).with_name("application_suite.py")))
F=runpy.run_path(str(Path(__file__).with_name("four_fronts_science.py")))
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pareto():
    lib=RotationLibrary(max_depth=24,max_states=32768)
    rng=random.Random(731)
    tasks=[(axis,k*math.pi/8,"nominal") for axis in "xyz" for k in range(16)]
    tasks += [(axis,rng.uniform(-math.pi,math.pi),"unseen") for axis in "xyz" for _ in range(12)]
    prefixes=[lib._entries[0]]+random.Random(411).sample(list(lib._entries[1:]),127)
    # Same sample, shortest prefixes first; no outcome-dependent tuning.
    prefixes.sort(key=lambda r:(len(r[1]),r[1]))
    by_word={w:p for p,w in lib._entries}
    gates=dict(zip("xyz",(RXGate,RYGate,RZGate)));rows=[]
    for axis,angle,kind in tasks:
        half=math.remainder(angle,2*math.pi)/2
        q=[math.cos(half),0.,0.,0.];q["xyz".index(axis)+1]=math.sin(half);target=tuple(q)
        old=lib.synthesize(axis,angle,tolerance=.1)
        w=tuple(o.gate for o in old.program.operations)
        pool=[(old.estimated_error,len(w),w)]
        hits={};start=time.perf_counter_ns()
        for i,(p,w) in enumerate(prefixes,1):
            inverse=(p[0],-p[1],-p[2],-p[3])
            (_,_,suffix),_=_nearest_index(lib._index,_canonical(_mul(target,inverse)))
            word=w+suffix
            e=_distance(_canonical(_mul(by_word[suffix],p)),target)
            if len(word)<=48:pool.append((e,len(word),word))
            for tol in (.01,.025,.05):
                admitted=[(n,e,w) for e,n,w in pool if e<=tol]
                if admitted and tol not in hits:
                    n,e,w=min(admitted);hits[tol]=(i,n,e,w,time.perf_counter_ns()-start)
            if i not in (16,32,64,128):continue
            for tol in (.01,.025,.05):
                admitted=[(n,e,w) for e,n,w in pool if e<=tol]
                selected=min(admitted) if admitted else None
                def validate(s):
                    if s is None:return None
                    n,e,w=s;p=ProgramIR(1,tuple(Operation(g,(0,)) for g in w))
                    actual=F["phase_norm"](Operator(gates[axis](angle)).data,Operator(to_qiskit(p)).data)
                    need(abs(actual-e)<1e-9 and actual<=tol+1e-12,"radius parity")
                    return dict(gates=n,error=actual,word=w)
                first=hits.get(tol);early=None
                if first:
                    early=validate(first[1:4]);early.update(probes=first[0],elapsed_ns=first[4])
                rows.append(dict(axis=axis,angle=angle,kind=kind,budget=i,tolerance=tol,shortest=validate(selected),first_hit=early,baseline_error=old.estimated_error))
    groups=[]
    for kind,budget,tol in sorted({(r["kind"],r["budget"],r["tolerance"]) for r in rows}):
        group=[r for r in rows if (r["kind"],r["budget"],r["tolerance"])==(kind,budget,tol)]
        ok=[r for r in group if r["shortest"] is not None]
        groups.append(dict(kind=kind,budget=budget,tolerance=tol,count=len(group),admitted=len(ok),total_gates=sum(r["shortest"]["gates"] for r in ok),first_hit_total_gates=sum(r["first_hit"]["gates"] for r in ok),median_first_hit_probes=statistics.median(r["first_hit"]["probes"] for r in ok) if ok else None))
    return dict(scope="same 128 prefixes, ordered by length; first-hit vs shortest admitted within sampled pool, not global optimum; matrix checks",groups=groups,rows=rows)
def route_profile():
    rows=[]
    for n in (8,10,12):
        edges=sorted({tuple(sorted((i,(i+1)%n))) for i in range(n)}|{(i,i+n//2) for i in range(n//2)})
        costs=np.array([sum(((i>>a)&1)!=((i>>b)&1) for a,b in edges) for i in range(1<<n)])
        params=random.Random(42+n).sample(list(itertools.product(range(8),repeat=4)),8)
        for p in params:
            ops=[("h",(i,)) for i in range(n)]
            for l in range(2):
                gamma,beta=p[2*l:2*l+2]
                for a,b in edges:ops += [("cx",(a,b))]+A["rz"](-gamma,b)+[("cx",(a,b))]
                for w in range(n):ops+=A["rx"](beta,w)
            c=Circuit(n);q=QuantumCircuit(n)
            for name,w in ops:c.append(name,*w);getattr(q,name)(*w)
            program=c.snapshot()
            def run(arm):
                if arm=="qiskit":return np.asarray(Statevector.from_instruction(q).data),None
                r,u=execute(program,ExecutionPolicy(backend=arm,max_support=65536,max_work=4_000_000))
                if arm=="dense":return np.asarray(r.amplitudes),u
                arr=np.zeros(1<<n,complex)
                for i,a in r.amplitudes:arr[i]=a
                return arr,u
            ref,_=run("qiskit");arms={}
            for arm in ("dense","sparse","qiskit"):
                s,u=run(arm);delta=float(np.max(abs(s-ref)));need(delta<1e-9,"amplitude parity")
                arms[arm]=dict(samples_ns=[],delta=delta,loss=-float(np.dot(abs(s)**2,costs)),work=u.work if u else None,support=u.peak_support if u else None)
            order=["dense","sparse","qiskit"]
            for _ in range(3):
                for arm in order+order[::-1]:
                    start=time.perf_counter_ns();s,u=run(arm);elapsed=time.perf_counter_ns()-start
                    need(float(np.max(abs(s-ref)))<1e-9,"repeat drift")
                    arms[arm]["samples_ns"].append(elapsed)
            for r in arms.values():r["median_ns"]=statistics.median(r["samples_ns"])
            rows.append(dict(width=n,parameters=p,gates=len(ops),arms=arms))
    groups=[]
    for n in (8,10,12):
        group=[r for r in rows if r["width"]==n]
        groups.append(dict(width=n,cases=len(group),median_ms={a:statistics.median(r["arms"][a]["median_ns"] for r in group)/1e6 for a in ("dense","sparse","qiskit")},max_delta=max(r["arms"][a]["delta"] for r in group for a in ("dense","sparse","qiskit"))))
    return dict(scope="prepared circuits, numerical execution and dense array conversion only; 8 fixed parameter sets per width, 6 interleaved timings, no automatic backend selection",groups=groups,rows=rows)
def ansatz():
    from pyscf import gto,scf,ao2mo,fci
    rows=[];lib=RotationLibrary(max_depth=24,max_states=32768)
    for d in (1.6,2.5):
        mol=gto.M(atom=f"Li 0 0 0; H 0 0 {d}",basis="sto-3g",unit="Angstrom",spin=0,verbose=0)
        mf=scf.RHF(mol);mf.conv_tol=1e-11;mf.kernel();need(mf.converged,"RHF")
        mo=mf.mo_coeff;n=mo.shape[1];h=mo.T@mf.get_hcore()@mo;eri=ao2mo.restore(1,ao2mo.kernel(mol,mo),n)
        core=mol.energy_nuc()+2*h[0,0]+eri[0,0,0,0];active=(1,2,3,4)
        ha=np.array([[h[p,q]+2*eri[p,q,0,0]-eri[p,0,0,q] for q in active] for p in active])
        ea=eri[np.ix_(active,active,active,active)].copy();sol=fci.direct_spin1.FCI(mol);sol.conv_tol=1e-12
        exact,_=sol.kernel(ha,ea,4,(1,1),ecore=core)
        absorbed=fci.direct_spin1.absorb_h1e(ha,ea,4,(1,1),.5)
        mat=np.column_stack([fci.direct_spin1.contract_2e(absorbed,e.reshape(4,4),4,(1,1)).ravel() for e in np.eye(16)])+np.eye(16)*core
        need(abs(np.linalg.eigvalsh(mat)[0]-exact)<1e-8,"CAS reference")
        for layers in (1,2):
            def circuit(p,discrete=False):
                c=Circuit(4) if discrete else QuantumCircuit(4)
                for l in range(layers+1):
                    for w in range(4):
                        angle=float(p[l*4+w])
                        if discrete:c.extend(lib.synthesize("y",angle,tolerance=.1).require().program,wires=(w,))
                        else:c.ry(angle,w)
                    if l<layers:
                        c.cx(0,2);c.cx(1,3)
                        if l%2:c.cx(0,1);c.cx(2,3)
                return c.snapshot() if discrete else c
            def energy(s):return float(np.vdot(s,mat@s).real)
            def loss(p):return energy(np.asarray(Statevector.from_instruction(circuit(p)).data))
            dim=4*(layers+1);trials=[]
            for x0 in (np.zeros(dim),np.random.default_rng(17).uniform(-.2,.2,dim),np.random.default_rng(31).uniform(-math.pi,math.pi,dim)):
                r=minimize(loss,x0,method="COBYLA",options={"maxiter":512,"tol":1e-8})
                trials.append(dict(values=r.x.tolist(),loss=float(r.fun),evaluations=int(r.nfev),converged=bool(r.success)))
            best=min(trials,key=lambda r:r["loss"])
            # Discrete replay of the same angles, not discrete reoptimization.
            try:p=circuit(best["values"],True)
            except ValueError as exc:replay=dict(status="TOLERANCE_MISS",reason=str(exc))
            else:
                ops=[(o.gate,o.wires) for o in p.operations]
                delta=A["state_check"](4,ops);e=energy(A["qc_state"](4,ops))
                need(e>=exact-1e-8,"variational bound")
                replay=dict(status="PASS",error_ha=e-float(exact),gates=len(ops),oracle_delta=delta)
            rows.append(dict(distance_angstrom=d,layers=layers,parameters=dim,casci_ha=float(exact),continuous_error_ha=best["loss"]-float(exact),trials=trials,discrete_replay=replay))
    return dict(scope="LiH CAS(2e,4o), continuous Qiskit optimization of one/two layers, fixed selected angles replay on QContract finite gates; no discrete reoptimization",rows=rows)
def main():
    task,out=sys.argv[1:];r={"pareto":pareto,"route-profile":route_profile,"ansatz":ansatz}[task]()
    r.update(task=task,schema="qcontract.bottleneck-controls/v1")
    Path(out).write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps(dict(task=task,summary=r.get("groups",r["rows"]))))
if __name__=="__main__":main()

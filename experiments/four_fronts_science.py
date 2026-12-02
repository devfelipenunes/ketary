"""Exploratory precision and larger scientific workloads on the installed wheel."""
import json,math,random,statistics,sys,time,runpy
from pathlib import Path
import numpy as np
from qiskit.quantum_info import Operator
from qiskit.circuit.library import RXGate,RYGate,RZGate
from qcontract import Circuit
from qcontract.models import Operation,ProgramIR
from qcontract.qiskit_adapter import to_qiskit
from qcontract.variational import RotationLibrary,_mul,_canonical,_nearest_index,_distance,minimize_grid
A=runpy.run_path(str(Path(__file__).with_name("application_suite.py")))
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def phase_norm(a,b):
    a=a/np.sqrt(np.linalg.det(a));b=b/np.sqrt(np.linalg.det(b))
    return float(min(np.linalg.norm(a-b,2),np.linalg.norm(a+b,2)))
def precision():
    t=time.perf_counter_ns();lib=RotationLibrary(max_depth=24,max_states=32768);prep=time.perf_counter_ns()-t
    rng=random.Random(731)
    tasks=[(axis,k*math.pi/8,"nominal") for axis in "xyz" for k in range(16)]
    tasks += [(axis,rng.uniform(-math.pi,math.pi),"unseen") for axis in "xyz" for _ in range(12)]
    # Sample a reproducible set of prefixes; suffix index stays fixed.
    # q_target = q_suffix * q_prefix, so query target * inverse(prefix).
    prefixes=[lib._entries[0]]+random.Random(411).sample(list(lib._entries[1:]),127)
    gates=dict(zip("xyz",(RXGate,RYGate,RZGate)));rows=[]
    # Recover exact stored quaternion by word (not a new library).
    by_word={w:p for p,w in lib._entries}
    for axis,angle,kind in tasks:
        start=time.perf_counter_ns()
        old=lib.synthesize(axis,angle,tolerance=.1)
        old_ns=time.perf_counter_ns()-start
        half=math.remainder(angle,2*math.pi)/2
        q=[math.cos(half),0.,0.,0.];q["xyz".index(axis)+1]=math.sin(half);target=tuple(q)
        word=tuple(o.gate for o in old.program.operations)
        best=(old.estimated_error,len(word),word);start=time.perf_counter_ns()
        for p,w in prefixes:
            inverse=(p[0],-p[1],-p[2],-p[3])
            (_,_,suffix),_=_nearest_index(lib._index,_canonical(_mul(target,inverse)))
            candidate=w+suffix
            if len(candidate)>48:continue
            error=_distance(_canonical(_mul(by_word[suffix],p)),target)
            best=min(best,(error,len(candidate),candidate))
        elapsed=time.perf_counter_ns()-start
        new=ProgramIR(1,tuple(Operation(g,(0,)) for g in best[2]))
        ideal=Operator(gates[axis](angle)).data
        measured=phase_norm(ideal,Operator(to_qiskit(new)).data)
        need(abs(measured-best[0])<1e-9,"independent matrix discrepancy")
        need(measured<=old.estimated_error+1e-9,"incumbent regression")
        rows.append(dict(axis=axis,angle=angle,kind=kind,old_error=old.estimated_error,new_error=measured,old_gates=len(word),new_gates=len(best[2]),word=best[2],old_ns=old_ns,search_ns=elapsed))
    summary=[]
    for kind in ("nominal","unseen"):
        r=[x for x in rows if x["kind"]==kind]
        summary.append(dict(kind=kind,count=len(r),coverage={str(t):[sum(x["old_error"]<=t for x in r),sum(x["new_error"]<=t for x in r)] for t in (.01,.025,.05,.1)},old_median=statistics.median(x["old_error"] for x in r),new_median=statistics.median(x["new_error"] for x in r),old_gates=sum(x["old_gates"] for x in r),new_gates=sum(x["new_gates"] for x in r),median_search_ms=statistics.median(x["search_ns"] for x in r)/1e6))
    return dict(scope="128 fixed prefix probes, exact stored suffix search, preserve incumbent, numerical phase-insensitive comparison; not global optimum or certificate",prepare_ns=prep,summary=summary,rows=rows)
def qaoa():
    rows=[]
    for n in (8,10):
        edges=sorted({tuple(sorted((i,(i+1)%n))) for i in range(n)}|{(i,i+n//2) for i in range(n//2)})
        costs=np.array([sum(((i>>a)&1)!=((i>>b)&1) for a,b in edges) for i in range(1<<n)])
        optimum=int(max(costs))
        def ops(p):
            seq=[("h",(i,)) for i in range(n)]
            for l in range(2):
                gamma,beta=p[2*l:2*l+2]
                for a,b in edges:seq += [("cx",(a,b))]+A["rz"](-gamma,b)+[("cx",(a,b))]
                for w in range(n):seq+=A["rx"](beta,w)
            return seq
        arms={}
        for arm,fn in A["ROUTES"].items():
            def score(p):return -float(np.dot(abs(fn(n,ops(p)))**2,costs))
            start=time.perf_counter_ns();r=minimize_grid(score,4,levels=8,max_evaluations=128,seed=42)
            arms[arm]=dict(parameters=r.parameters,loss=r.loss,trace=r.trace,elapsed_ns=time.perf_counter_ns()-start,evaluations=r.evaluations)
        a,b=arms.values();need([p for p,_ in a["trace"]]==[p for p,_ in b["trace"]],"candidate drift")
        delta=max(abs(v-w) for (_,v),(_,w) in zip(a["trace"],b["trace"],strict=True))
        need(delta<1e-9,"objective mismatch")
        # Replay both incumbents, allow floating tie differences.
        for arm in arms.values():
            seq=ops(arm["parameters"]);arm["oracle_delta"]=A["state_check"](n,seq)
            arm["ratio"]=-arm["loss"]/optimum
        rows.append(dict(width=n,edges=edges,exact_maxcut=optimum,uniform_expected_cut=float(np.mean(costs)),max_loss_delta=delta,arms=arms))
    return dict(scope="8/10 qubit QAOA p2, equal 128 candidate budget, exhaustive classical maxcut, ideal simulation",rows=rows)
def chemistry():
    from pyscf import gto,scf,ao2mo,fci
    rows=[]
    for d in (1.6,2.5):
        mol=gto.M(atom=f"Li 0 0 0; H 0 0 {d}",basis="sto-3g",unit="Angstrom",spin=0,verbose=0)
        mf=scf.RHF(mol);mf.conv_tol=1e-11;mf.kernel();need(mf.converged,"RHF")
        mo=mf.mo_coeff;n=mo.shape[1];h=mo.T@mf.get_hcore()@mo;eri=ao2mo.restore(1,ao2mo.kernel(mol,mo),n)
        core=mol.energy_nuc()+2*h[0,0]+eri[0,0,0,0]
        active=(1,2,3,4)
        ha=np.array([[h[p,q]+2*eri[p,q,0,0]-eri[p,0,0,q] for q in active] for p in active])
        ea=eri[np.ix_(active,active,active,active)].copy()
        sol=fci.direct_spin1.FCI(mol);sol.conv_tol=1e-12
        exact,_=sol.kernel(ha,ea,4,(1,1),ecore=core)
        absorbed=fci.direct_spin1.absorb_h1e(ha,ea,4,(1,1),.5)
        mat=np.column_stack([fci.direct_spin1.contract_2e(absorbed,e.reshape(4,4),4,(1,1)).ravel() for e in np.eye(16)])+np.eye(16)*core
        need(np.max(abs(mat-mat.T))<1e-9 and abs(np.linalg.eigvalsh(mat)[0]-exact)<1e-8,"CAS reference")
        def ops(p):
            return sum((A["ry"](p[i],i) for i in range(4)),[])+[("cx",(0,2)),("cx",(1,3))]+sum((A["ry"](p[i+4],i) for i in range(4)),[])
        def energy(s):return float(np.vdot(s,mat@s).real)
        arms={}
        for arm,fn in A["ROUTES"].items():
            start=time.perf_counter_ns();r=minimize_grid(lambda p:energy(fn(4,ops(p))),8,levels=8,max_evaluations=512,seed=42)
            arms[arm]=dict(parameters=r.parameters,loss=r.loss,error_ha=r.loss-float(exact),trace=r.trace,elapsed_ns=time.perf_counter_ns()-start,evaluations=r.evaluations)
        a,b=arms.values();need([p for p,_ in a["trace"]]==[p for p,_ in b["trace"]],"candidate drift")
        delta=max(abs(v-w) for (_,v),(_,w) in zip(a["trace"],b["trace"],strict=True))
        need(delta<1e-9,"energy mismatch")
        for arm in arms.values():
            need(arm["error_ha"]>=-1e-8,"variational bound")
            arm["oracle_delta"]=A["state_check"](4,ops(arm["parameters"]))
        rows.append(dict(distance_angstrom=d,casci_ha=float(exact),rhf_ha=float(mf.e_tot),max_loss_delta=delta,arms=arms))
    return dict(scope="LiH STO-3G CAS(2e,4o), 4 logical occupation-index qubits, not full molecular FCI; fixed 8-angle ansatz and 512 evaluations",rows=rows)
def main():
    task,out=sys.argv[1:];r={"precision":precision,"qaoa":qaoa,"chemistry":chemistry}[task]()
    r.update(task=task,schema="qcontract.four-fronts-science/v1")
    Path(out).write_text(json.dumps(r,indent=2)+"\n")
    def trim(v):
        if isinstance(v,dict):return {k:trim(x) for k,x in v.items() if k not in ("trace","word")}
        if isinstance(v,list):return [trim(x) for x in v]
        return v
    print(json.dumps(trim({"task":task,"scope":r["scope"],"summary":r.get("summary",r["rows"])})))
if __name__=="__main__":main()

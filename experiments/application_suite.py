"""Application workloads on frozen #712 wheels. No SDK modifications.
Matched discrete optimization, separate Qiskit continuous capability baseline,
independent NumPy gate oracle. Ideal CPU simulation, not production deployment.
"""
import itertools,json,math,sys,time,random,statistics,importlib.metadata as md
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qcontract import Circuit,ContractIR
from qcontract.execution_policy import execute,ExecutionPolicy
from qcontract.next_session import VerificationSession

H=np.array([[1,1],[1,-1]],complex)/math.sqrt(2)
S=np.diag([1,1j]);T=np.diag([1,np.exp(1j*math.pi/4)])
X=np.array([[0,1],[1,0]],complex)
M={"h":H,"s":S,"sdg":S.conj().T,"t":T,"tdg":T.conj().T,"x":X,"z":np.diag([1,-1])}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def g(name,*w):return (name,w)
def rz(k,w):
    k=int(k)%8
    return [g("t",w)]*k if k<=4 else [g("tdg",w)]*(8-k)
def rx(k,w):return [g("h",w)]+rz(k,w)+[g("h",w)]
def ry(k,w):return [g("sdg",w)]+rx(k,w)+[g("s",w)]
def oracle(n,ops):
    s=np.zeros(1<<n,complex);s[0]=1
    for name,w in ops:
        if name=="cx":
            c,t=w
            for i in range(len(s)):
                if i&(1<<c) and not i&(1<<t):
                    j=i|(1<<t);s[i],s[j]=s[j],s[i]
        else:
            bit=1<<w[0]
            for i in range(len(s)):
                if not i&bit:
                    j=i|bit;s[i],s[j]=M[name]@np.array([s[i],s[j]])
    return s
def qiskit_state(n,ops):
    c=QuantumCircuit(n)
    for name,w in ops:getattr(c,name)(*w)
    return np.asarray(Statevector.from_instruction(c).data)
def qc_state(n,ops):
    c=Circuit(n)
    for name,w in ops:c.append(name,*w)
    state,usage=execute(c.snapshot(),ExecutionPolicy(backend="dense",max_support=1<<n,max_work=1_000_000))
    return np.asarray(state.amplitudes)
ROUTES={"qiskit":qiskit_state,"qcontract":qc_state}
def state_check(n,ops):
    a,b,o=qiskit_state(n,ops),qc_state(n,ops),oracle(n,ops)
    delta=max(float(np.max(abs(a-o))),float(np.max(abs(b-o))))
    need(delta<1e-9,"state oracle mismatch")
    return delta
def optimize_grid(dim,score,*,full=False):
    """Fixed independent searches; preserve candidate losses and timings."""
    t=time.perf_counter_ns();seen={}
    def ev(p):
        p=tuple(int(x)%8 for x in p)
        if p not in seen:seen[p]=float(score(p))
        return (round(seen[p],10),p)
    if full:
        best=min(ev(p) for p in itertools.product(range(8),repeat=dim))
    else:
        best=None
        for init in ((0,)*dim,(2,)*dim,(5,)*dim):
            cur=ev(init)
            for _ in range(3):
                prev=cur
                for j in range(dim):
                    cur=min(ev(cur[1][:j]+(k,)+cur[1][j+1:]) for k in range(8))
                if cur==prev:break
            if best is None or cur<best:best=cur
    return dict(parameters=list(best[1]),loss=seen[best[1]],evaluations=len(seen),elapsed_ns=time.perf_counter_ns()-t,trace=[dict(parameters=p,loss=v) for p,v in sorted(seen.items())])
def compare(a,b):
    x={tuple(v["parameters"]):v["loss"] for v in a["trace"]};y={tuple(v["parameters"]):v["loss"] for v in b["trace"]}
    need(x.keys()==y.keys(),"search path drift")
    delta=max(abs(x[k]-y[k]) for k in x)
    need(delta<1e-9,"objective mismatch")
    need(a["parameters"]==b["parameters"],"selected params drift")
    return delta
def continuous(dim,loss):
    t=time.perf_counter_ns();records=[]
    for x0 in (np.zeros(dim),np.ones(dim)*.7,np.ones(dim)*2.1):
        res=minimize(loss,x0,method="COBYLA",options={"maxiter":200,"tol":1e-7})
        records.append(dict(parameters=res.x.tolist(),loss=float(res.fun),evaluations=int(res.nfev),success=bool(res.success)))
    return dict(best=min(records,key=lambda r:r["loss"]),restarts=records,elapsed_ns=time.perf_counter_ns()-t)
def lithium():
    from pyscf import gto,scf,ao2mo,fci
    rows=[]
    for d in (1.2,1.6,2.5):
        mol=gto.M(atom=f"Li 0 0 0; H 0 0 {d}",basis="sto-3g",unit="Angstrom",spin=0,verbose=0)
        mf=scf.RHF(mol);mf.conv_tol=1e-11;mf.kernel();need(mf.converged,"LiH RHF")
        mo=mf.mo_coeff;n=mo.shape[1]
        h=mo.T@mf.get_hcore()@mo
        eri=ao2mo.restore(1,ao2mo.kernel(mol,mo),n)
        core=mol.energy_nuc()+2*h[0,0]+eri[0,0,0,0]
        active=(1,2);ha=np.array([[h[p,q]+2*eri[p,q,0,0]-eri[p,0,0,q] for q in active] for p in active])
        ea=eri[np.ix_(active,active,active,active)].copy()
        sol=fci.direct_spin1.FCI(mol);sol.conv_tol=1e-12
        exact,_=sol.kernel(ha,ea,2,(1,1),ecore=core)
        absorbed=fci.direct_spin1.absorb_h1e(ha,ea,2,(1,1),.5)
        mat=np.column_stack([fci.direct_spin1.contract_2e(absorbed,e.reshape(2,2),2,(1,1)).ravel() for e in np.eye(4)])+np.eye(4)*core
        need(np.max(abs(mat-mat.T))<1e-9 and abs(np.linalg.eigvalsh(mat)[0]-exact)<1e-8,"CAS reference")
        # Two logical occupation indices encode 1 alpha and 1 beta electron in
        # two active spatial orbitals. This is NOT a full JW molecular simulation.
        def ops(p):return ry(p[0],0)+ry(p[1],1)+[g("cx",0,1)]+ry(p[2],0)+ry(p[3],1)
        def energy(s):return float(np.vdot(s,mat@s).real)
        res={arm:optimize_grid(4,lambda p,fn=fn:energy(fn(2,ops(p)))) for arm,fn in ROUTES.items()}
        delta=compare(res["qiskit"],res["qcontract"])
        allp=[r["parameters"] for r in res["qcontract"]["trace"]]
        oracle_delta=max(state_check(2,ops(p)) for p in allp)
        def closs(p):
            c=QuantumCircuit(2);c.ry(p[0],0);c.ry(p[1],1);c.cx(0,1);c.ry(p[2],0);c.ry(p[3],1)
            return energy(np.asarray(Statevector.from_instruction(c).data))
        cont=continuous(4,closs)
        for r in list(res.values())+[cont["best"]]:
            r["error_ha"]=r["loss"]-float(exact);need(r["error_ha"]>=-1e-8,"CAS variational bound")
        rows.append(dict(distance_angstrom=d,rhf_ha=float(mf.e_tot),casci_ha=float(exact),frozen_core_energy_ha=float(core),active_orbitals=list(active),matrix_ha=mat.tolist(),discrete=res,continuous_qiskit=cont,matched_loss_delta=delta,oracle_state_delta=oracle_delta))
    return dict(scope="LiH STO-3G CAS(2 electrons,2 orbitals), frozen occupied orbital; two logical qubits, not full molecular FCI or general chemistry frontend",rows=rows)
def classifier(which):
    from sklearn.datasets import load_iris
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    if which=="iris":
        ds=load_iris();mask=ds.target>0
        data=ds.data[mask,2:4];labels=ds.target[mask]-1
        train,test=train_test_split(np.arange(len(labels)),test_size=.3,random_state=42,stratify=labels)
        lo=data[train].min(axis=0);hi=data[train].max(axis=0)
        encoded=np.rint(7*np.clip((data-lo)/(hi-lo),0,1)).astype(int)
    else:
        # Reproducible noisy XOR, non-overlapping train/test draws.
        rng=np.random.default_rng(42);labels=[];data=[]
        for a,b in itertools.product((0,1),repeat=2):
            for _ in range(24):
                data.append(np.clip(np.array([a,b])+rng.normal(0,.17,2),0,1));labels.append(a^b)
        data=np.array(data);labels=np.array(labels)
        train,test=train_test_split(np.arange(len(labels)),test_size=.25,random_state=42,stratify=labels)
        encoded=np.rint(4*data).astype(int)
    need(not set(train)&set(test),"split leakage")
    def ops(x,p):return ry(x[0],0)+ry(x[1],1)+ry(p[0],0)+ry(p[1],1)+[g("cx",0,1)]+ry(p[2],1)
    # Probability of wire 1 = 1; fixed squared-error training objective.
    def prob(s):return float(sum(abs(s[i])**2 for i in (2,3)))
    unique=sorted({tuple(encoded[i]) for i in range(len(labels))})
    def predict(fn,p):
        lut={x:prob(fn(2,ops(x,p))) for x in unique}
        return np.array([lut[tuple(x)] for x in encoded])
    def loss(fn,p):
        pred=predict(fn,p)
        return float(np.mean((pred[train]-labels[train])**2))
    def metrics(pred):
        return dict(train_accuracy=float(np.mean((pred[train]>=.5)==labels[train])),test_accuracy=float(np.mean((pred[test]>=.5)==labels[test])),train_mse=float(np.mean((pred[train]-labels[train])**2)),test_mse=float(np.mean((pred[test]-labels[test])**2)),probabilities=pred.tolist())
    res={arm:optimize_grid(3,lambda p,fn=fn:loss(fn,p)) for arm,fn in ROUTES.items()}
    delta=compare(res["qiskit"],res["qcontract"])
    for arm,fn in ROUTES.items():res[arm]["metrics"]=metrics(predict(fn,res[arm]["parameters"]))
    oracle_delta=max(state_check(2,ops(x,p["parameters"])) for x in unique for p in res["qcontract"]["trace"])
    def cpred(p):
        lut={}
        for x in unique:
            c=QuantumCircuit(2);c.ry(x[0]*math.pi/4,0);c.ry(x[1]*math.pi/4,1);c.ry(p[0],0);c.ry(p[1],1);c.cx(0,1);c.ry(p[2],1)
            lut[x]=prob(np.asarray(Statevector.from_instruction(c).data))
        return np.array([lut[tuple(x)] for x in encoded])
    cont=continuous(3,lambda p:float(np.mean((cpred(p)[train]-labels[train])**2)))
    cont["metrics"]=metrics(cpred(cont["best"]["parameters"]))
    lr=LogisticRegression(random_state=42).fit(encoded[train],labels[train])
    classic=metrics(lr.predict_proba(encoded)[:,1])
    return dict(scope="binary Iris versicolor/virginica or noisy XOR QNN; trainable 3-angle ansatz; shared quantized features; not quantum advantage or deep learning",dataset=which,train_ids=train.tolist(),test_ids=test.tolist(),labels=labels.tolist(),encoded=encoded.tolist(),discrete=res,continuous_qiskit=cont,classical_logistic=classic,matched_loss_delta=delta,oracle_state_delta=oracle_delta)
def qaoa():
    rows=[]
    for n,edges in ((4,[(0,1),(1,2),(2,3),(3,0),(0,2)]),(6,[(i,(i+1)%6) for i in range(6)]+[(0,3),(1,4),(2,5)])):
        cost=np.array([sum(((i>>a)&1)!=((i>>b)&1) for a,b in edges) for i in range(1<<n)])
        optimum=int(max(cost));uniform=float(np.mean(cost))
        for depth in (1,2):
            def ops(p):
                seq=[g("h",i) for i in range(n)]
                for layer in range(depth):
                    gamma,beta=p[2*layer:2*layer+2]
                    for a,b in edges:seq += [g("cx",a,b)]+rz(-gamma,b)+[g("cx",a,b)]
                    for w in range(n):seq+=rx(beta,w)
                return seq
            def loss(s):return -float(np.dot(abs(s)**2,cost))
            res={arm:optimize_grid(2*depth,lambda p,fn=fn:loss(fn(n,ops(p))),full=depth==1) for arm,fn in ROUTES.items()}
            delta=compare(res["qiskit"],res["qcontract"])
            oracle_delta=max(state_check(n,ops(p["parameters"])) for p in res["qcontract"]["trace"])
            def cs(p):
                c=QuantumCircuit(n);c.h(range(n))
                for l in range(depth):
                    for a,b in edges:c.rzz(-p[2*l],a,b)
                    for w in range(n):c.rx(p[2*l+1],w)
                return np.asarray(Statevector.from_instruction(c).data)
            cont=continuous(2*depth,lambda p:loss(cs(p)))
            def metrics(s):
                probs=abs(s)**2
                return dict(expected_cut=-loss(s),approximation_ratio=-loss(s)/optimum,optimal_probability=float(sum(probs[cost==optimum])))
            for arm,fn in ROUTES.items():res[arm]["metrics"]=metrics(fn(n,ops(res[arm]["parameters"])))
            cont["metrics"]=metrics(cs(cont["best"]["parameters"]))
            rows.append(dict(width=n,edges=edges,depth=depth,exact_maxcut=optimum,uniform_expected_cut=uniform,discrete=res,continuous_qiskit=cont,matched_loss_delta=delta,oracle_state_delta=oracle_delta))
    return dict(scope="small Max-Cut QAOA p=1/2, matched discrete gate synthesis, continuous Qiskit baseline, exhaustive classical cut oracle",rows=rows)
def main():
    task,out=sys.argv[1:]
    t=time.perf_counter_ns()
    result={"lih":lithium,"iris":lambda:classifier("iris"),"qnn":lambda:classifier("qnn"),"qaoa":qaoa}[task]()
    result.update(schema="qcontract.application-suite/v1",task=task,elapsed_ns=time.perf_counter_ns()-t,versions={k:md.version(k) for k in ("qcontract-p02-core-local","qiskit","numpy","scipy")})
    Path(out).write_text(json.dumps(result,indent=2)+"\n")
    def short(r):
        return {k:v for k,v in r.items() if k not in ("trace","probabilities","encoded","labels","train_ids","test_ids","matrix_ha")}
    if "rows" in result:
        for row in result["rows"]:
            print(json.dumps({"task":task,"summary":short({k:v for k,v in row.items() if k not in ("discrete","continuous_qiskit")}),"discrete":{a:short(v) for a,v in row["discrete"].items()},"continuous":row["continuous_qiskit"]["best"]}))
    else:
        print(json.dumps({"task":task,"matched_loss_delta":result["matched_loss_delta"],"oracle_state_delta":result["oracle_state_delta"],"discrete":{a:{**short(v),"metrics":short(v["metrics"])} for a,v in result["discrete"].items()},"continuous":short(result["continuous_qiskit"]["metrics"]),"classical":short(result["classical_logistic"])}))
if __name__=="__main__":main()

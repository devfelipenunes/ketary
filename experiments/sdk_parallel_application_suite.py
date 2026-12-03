"""Six independent application workloads on the frozen QContract Alpha.

Numerical execution is not exact certification. Separate exact Clifford
contracts test admitted primitives; application-specific independent oracles
validate numerical semantics. Financial scenarios synthetic, not advice.
"""
import itertools,json,math,random,sys
from pathlib import Path
import numpy as np
from qcontract import Circuit,ContractIR,Observable,ProgramIR,ExecutionPolicy
from qcontract.models import Operation
from qcontract.sdk_workflow import bind
from qcontract.execution_policy import execute
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector,Operator

def qiskit(p):
    q=QuantumCircuit(p.width)
    for o in p.operations:getattr(q,o.gate)(*o.wires)
    return q

def checked_state(p):
    a=np.asarray(execute(p,ExecutionPolicy(backend="dense-vector"))[0].amplitudes)
    b=Statevector.from_instruction(qiskit(p)).data
    err=float(max(np.max(abs(abs(a)**2-abs(b)**2)),abs(1-abs(np.vdot(a,b))**2)))
    assert err<1e-9,(p.digest,err)
    return a,err

def phase(c,w,k):
    k=int(k)%8
    for _ in range(k if k<=4 else 8-k):
        (c.t if k<=4 else c.tdg)(w)

def ry(c,w,k):
    # Ry(k*pi/4) modulo global phase.
    c.sdg(w).h(w);phase(c,w,k);c.h(w).s(w)

def exact_check(p,plan):
    f=bind(plan);r=f.verify(p)
    assert r.portable_complete
    replay=f.replay(p,r.evidence)
    assert replay.status=="valid" and replay.verdicts==tuple(x.verdict for x in r.rows)
    return r.accepted

def parity_contract():
    intent=ContractIR.transitions(2,X_control=("IX","XX"),X_target=("XI","XI"),Z_control=("IZ","IZ"),Z_target=("ZZ","ZI"))
    assert exact_check(Circuit(2).cx(0,1).snapshot(),intent)
    assert not exact_check(Circuit(2).cx(1,0).snapshot(),intent)

def molecular():
    from pyscf import gto,scf,ao2mo,fci
    rows=[];parity_contract()
    # FCI in two spatial orbitals and one alpha/beta electron; 4 determinant
    # amplitudes encoded in two occupation-index qubits. Not full LiH FCI.
    for atom,distances,active in (("H",(0.74,1.4),(0,1)),("Li",(1.6,2.5),(1,2))):
        for d in distances:
            mol=gto.M(atom=f"{atom} 0 0 0; H 0 0 {d}",basis="sto-3g",unit="Angstrom",spin=0,verbose=0)
            mf=scf.RHF(mol);mf.conv_tol=1e-11;mf.kernel();assert mf.converged
            mo=mf.mo_coeff;n=mo.shape[1];h=mo.T@mf.get_hcore()@mo
            eri=ao2mo.restore(1,ao2mo.kernel(mol,mo),n)
            core=mol.energy_nuc();ha=h[np.ix_(active,active)].copy()
            if atom=="Li":
                core+=2*h[0,0]+eri[0,0,0,0]
                ha=np.array([[h[p,q]+2*eri[p,q,0,0]-eri[p,0,0,q] for q in active] for p in active])
            ea=eri[np.ix_(active,active,active,active)].copy()
            solver=fci.direct_spin1.FCI(mol);solver.conv_tol=1e-12
            exact,_=solver.kernel(ha,ea,2,(1,1),ecore=core)
            absorbed=fci.direct_spin1.absorb_h1e(ha,ea,2,(1,1),.5)
            mat=np.column_stack([fci.direct_spin1.contract_2e(absorbed,e.reshape(2,2),2,(1,1)).ravel() for e in np.eye(4)])+np.eye(4)*core
            assert np.max(abs(mat-mat.T))<1e-9 and abs(np.linalg.eigvalsh(mat)[0]-exact)<1e-8
            candidates=[]
            for angles in itertools.product(range(8),repeat=2):
                c=Circuit(2);ry(c,0,angles[0]);c.cx(0,1);ry(c,1,angles[1])
                p=c.snapshot();a,err=checked_state(p)
                loss=float(np.vdot(a,mat@a).real)
                assert loss>=float(exact)-1e-8
                candidates.append((loss,angles,err))
            best=min(candidates)
            rows.append(dict(molecule="H2" if atom=="H" else "LiH",distance_angstrom=d,casci_ha=float(exact),rhf_ha=float(mf.e_tot),energy_ha=best[0],gap_ha=best[0]-float(exact),angles=best[1],cases=len(candidates),max_error=max(x[2] for x in candidates)))
    return dict(scope="PySCF STO-3G H2 full active orbitals and LiH CAS(2e,2o), 2 determinant-index wires, finite Ry ansatz; exact CASCI reference, not chemical accuracy promise",rows=rows)

def ccx(c,a,b,t):
    # Standard exact Toffoli decomposition, not relative-phase Toffoli.
    c.h(t).cx(b,t).tdg(t).cx(a,t).t(t).cx(b,t).tdg(t).cx(a,t).t(b).t(t).h(t).cx(a,b).t(a).tdg(b).cx(a,b)

def arithmetic():
    rows=[];parity_contract()
    # Reversible modular increment on 3 data wires; conditional increment
    # of 2-bit register with control; arithmetic truth tables AND phase.
    # Wider multi-control gates are intentionally outside this pilot.
    for kind in ("increment3","controlled_increment2"):
        c=Circuit(3)
        if kind=="increment3":
            ccx(c,0,1,2);c.cx(0,1).x(0)
            f=lambda x:(x+1)%8
        else:
            ccx(c,0,1,2);c.cx(0,1)
            f=lambda x:(x&1)|((((x>>1)+(x&1))%4)<<1)
        p=c.snapshot();target=np.zeros((8,8),complex)
        for x in range(8):target[f(x),x]=1
        bad_phase=p.then(Circuit(3).z(0).snapshot())
        bad_bit=p.then(Circuit(3).x(0).snapshot())
        good_phase=p.then(Circuit(3).x(0).z(0).x(0).z(0).snapshot())
        for name,q,want in (("correct",p,True),("phase-mutant",bad_phase,False),("bit-mutant",bad_bit,False),("global-phase",good_phase,True)):
            matrix=[]
            for x in range(8):
                prep=Circuit(3)
                for w in range(3):
                    if x>>w&1:prep.x(w)
                a,err=checked_state(prep.snapshot().then(q));matrix.append(a)
            u=np.column_stack(matrix);overlap=float(abs(np.trace(target.conj().T@u))/8)
            assert (abs(overlap-1)<1e-9)==want
            assert np.max(abs(u-Operator(qiskit(q)).data))<1e-9
            basis_only=bool(np.allclose(abs(u),abs(target),atol=1e-9))
            if name=="phase-mutant":assert basis_only
            rows.append(dict(kind=kind,case=name,accepted=want,overlap=overlap,basis_only_pass=basis_only,columns=8,gates=len(q.operations)))
    return dict(scope="two three-wire reversible arithmetic workloads, exhaustive complex matrix, exact contract only on parity primitive; no general large non-Clifford proof",rows=rows)

def ml():
    rows=[];parity_contract()
    # Fixed synthetic nonlinear classification; train/test split frozen
    # before model fit, no hyperparameter selection on test set.
    for seed in (71,307,911):
        rng=np.random.default_rng(seed)
        ids=rng.choice(512,size=80,replace=False)
        x=((ids[:,None]>>(3*np.arange(3)))&7)
        y=np.where((x[:,0]>=4)^(x[:,1]>=4),1.,-1.)
        order=rng.permutation(len(x));tr,te=order[:56],order[56:]
        states=[];err=0.
        for row in x:
            c=Circuit(3)
            for i,k in enumerate(row):ry(c,i,int(k))
            c.cx(0,1).cx(1,2)
            for i,k in enumerate(row):phase(c,i,int(k));c.h(i)
            a,e=checked_state(c.snapshot());states.append(a);err=max(err,e)
        states=np.array(states);K=abs(states.conj()@states.T)**2
        assert np.linalg.eigvalsh(K).min()>-1e-9 and np.max(abs(K.diagonal()-1))<1e-9
        # Same kernel ridge fit; fixed regularization and fixed baselines.
        z=x/7
        linear=1+z@z.T
        rbf=np.exp(-2*np.sum((z[:,None]-z[None,:])**2,axis=2))
        scores={}
        for name,k in (("quantum",K),("linear",linear),("rbf",rbf)):
            alpha=np.linalg.solve(k[np.ix_(tr,tr)]+.1*np.eye(len(tr)),y[tr])
            pred=np.where(k[np.ix_(te,tr)]@alpha>=0,1.,-1.)
            scores[name]=float(np.mean(pred==y[te]))
        rows.append(dict(seed=seed,train=len(tr),test=len(te),scores=scores,max_state_error=err))
    return dict(scope="synthetic XOR labels, fixed three-qubit feature map, kernel ridge, held-out comparison to linear and RBF; no generalization or quantum advantage claim",rows=rows)

def optimization():
    rows=[];parity_contract()
    for n,seed in itertools.product((6,8,10),(71,307)):
        rng=random.Random(seed)
        edges=[(i,j,rng.randrange(1,5)) for i in range(n) for j in range(i+1,n) if j==i+1 or rng.random()<.2]
        ix=np.arange(1<<n)
        cost=np.array([sum(w for i,j,w in edges if ((s>>i)^(s>>j))&1) for s in ix])
        candidates=[]
        for g,m in itertools.product(range(4),range(8)):
            c=Circuit(n)
            for i in range(n):c.h(i)
            for i,j,w in edges:
                c.cx(i,j);phase(c,j,g*w);c.cx(i,j)
            for i in range(n):
                c.h(i);phase(c,i,m);c.h(i)
            a,e=checked_state(c.snapshot())
            # Independent cost-vector diagonal and mixer.
            v=np.exp(.25j*np.pi*g*cost)/math.sqrt(1<<n)
            for i in range(n):
                v=np.cos(m*np.pi/8)*v-1j*np.sin(m*np.pi/8)*v[ix^(1<<i)]
            assert abs(abs(np.vdot(a,v))**2-1)<1e-9
            prob=abs(a)**2;expected=float(prob@cost)
            assert expected<=int(cost.max())+1e-9
            candidates.append((expected,g,m,float(prob[cost==cost.max()].sum()),e))
        best=max(candidates)
        rows.append(dict(n=n,seed=seed,edges=len(edges),cases=len(candidates),optimum=int(cost.max()),uniform=float(cost.mean()),best_expected=best[0],optimal_probability=best[3],max_error=max(x[4] for x in candidates)))
    return dict(scope="weighted MaxCut synthetic task partition, finite-angle depth-one QAOA, exact classical enumeration and uniform baseline",rows=rows)

def tail_metrics(values,prob,alpha):
    order=np.argsort(values);v=values[order];p=prob[order];c=np.cumsum(p)
    var=float(v[min(np.searchsorted(c,alpha,side="left"),len(v)-1)])
    tail=1-alpha;total=0.
    for loss,weight in zip(v[::-1],p[::-1]):
        take=min(tail,float(weight));total+=take*float(loss);tail-=take
        if tail<1e-14:break
    assert tail<1e-9
    return var,total/(1-alpha)

def risk():
    rows=[]
    for n,seed in itertools.product((4,6,8),(71,307)):
        rng=np.random.default_rng(seed);k=rng.integers(1,4,size=n);loss=rng.integers(1,10,size=n)
        c=Circuit(n)
        for i,a in enumerate(k):ry(c,i,int(a))
        for i in range(1,n):c.cx(0,i)
        a,e=checked_state(c.snapshot());prob=abs(a)**2
        ix=np.arange(1<<n);latent=((ix[:,None]>>np.arange(n))&1)
        rates=np.sin(k*np.pi/8)**2
        p=np.prod(np.where(latent,rates,1-rates),axis=1)
        dest=np.where(ix&1,ix^((1<<n)-2),ix);oracle=np.zeros(1<<n);oracle[dest]=p
        assert np.max(abs(prob-oracle))<1e-9
        losses=((ix[:,None]>>np.arange(n))&1)@loss
        for alpha in (.9,.95,.99):
            # Quantile boundaries can be numerically ambiguous; use the
            # exact analytic mass distribution for quantile reference.
            v,cv=tail_metrics(losses,oracle,alpha);qv,qcv=tail_metrics(losses,prob,alpha)
            assert abs(cv-qcv)<1e-8
            assert qv==v or abs(float(oracle[losses<=min(qv,v)].sum())-alpha)<1e-9
            rows.append(dict(n=n,seed=seed,alpha=alpha,var=v,cvar=cv,numeric_var=qv,numeric_cvar=qcv,max_error=e))
    parity_contract()
    return dict(scope="synthetic correlated Bernoulli exposures, discrete exact VaR/CVaR with fractional boundary mass; not market model, not amplitude estimation",rows=rows)

def derivatives():
    rows=[]
    # Risk-neutral equal-probability binomial tree; R=(u+d)/2.
    S=100.;u=1.25;d=.8;R=(u+d)/2
    for n in (4,6,8):
        c=Circuit(n)
        for i in range(n):c.h(i)
        p=c.snapshot()
        intent=ContractIR.states(n,**{f"uniform_{i}":Observable(n,1<<i,0) for i in range(n)})
        assert exact_check(p,intent)
        # Phase mutation changes amplitudes but not terminal probabilities.
        mutant=p.then(Circuit(n).z(0).snapshot());assert not exact_check(mutant,intent)
        a,e=checked_state(p);b,_=checked_state(mutant)
        prob=abs(a)**2;assert np.max(abs(prob-abs(b)**2))<1e-9
        prices=np.array([S*u**i.bit_count()*d**(n-i.bit_count()) for i in range(1<<n)])
        for K in (80.,100.,120.):
            call=float(prob@np.maximum(prices-K,0)/R**n);put=float(prob@np.maximum(K-prices,0)/R**n)
            assert sum(math.comb(n,i) for i in range(n+1))==2**n
            ca=sum(math.comb(n,i)*max(S*u**i*d**(n-i)-K,0) for i in range(n+1))/2**n/R**n
            pu=sum(math.comb(n,i)*max(K-S*u**i*d**(n-i),0) for i in range(n+1))/2**n/R**n
            assert max(abs(call-ca),abs(put-pu),abs(call-put-(S-K/R**n)))<1e-9,(n,K,call,ca,put,pu)
            rows.append(dict(n=n,strike=K,call=call,put=put,classical_call=ca,classical_put=pu,put_call_parity_error=abs(call-put-(S-K/R**n)),max_state_error=e))
    return dict(scope="synthetic risk-neutral binomial European call/put, statevector expectation not amplitude estimation; exact uniform preparation, numerical discounted payoff, no pricing advantage",rows=rows)

def exchange(c,a,b,m):
    # CNOT changes the second bit to the pair parity. Controlled Rx
    # only on odd parity, then inverse mapping. Exactly preserves weight.
    c.cx(a,b).h(a);phase(c,a,m);c.cx(b,a);phase(c,a,-m);c.cx(b,a);c.h(a).cx(a,b)

def portfolio_refined():
    rows=[];parity_contract()
    for m in range(4):
        c=Circuit(2);exchange(c,0,1,m);u=Operator(qiskit(c.snapshot())).data
        ideal=np.eye(4,dtype=complex);theta=m*np.pi/2
        ideal[1,1]=ideal[2,2]=np.cos(theta/2)
        ideal[1,2]=ideal[2,1]=-1j*np.sin(theta/2)
        assert abs(abs(np.trace(ideal.conj().T@u))/4-1)<1e-9
    for n,seed,risk in itertools.product((6,8,10),(71,307),(1,2)):
        rng=np.random.default_rng(seed);mu=rng.integers(1,9,size=n);f=rng.integers(-2,3,size=(3,n));cov=f.T@f+np.eye(n,dtype=int)
        ix=np.arange(1<<n);bits=((ix[:,None]>>np.arange(n))&1);k=n//2
        feasible=bits.sum(axis=1)==k;cost=risk*np.einsum("bi,ij,bj->b",bits,cov,bits)-bits@mu
        opt=int(cost[feasible].min());uniform=float(cost[feasible].mean())
        # Start from a cheap greedy marginal-cost construction, not the optimum.
        selected=[]
        for _ in range(k):
            chosen=min((i for i in range(n) if i not in selected),key=lambda i:(int(risk*(cov[i,i]+2*sum(cov[i,j] for j in selected))-mu[i]),i))
            selected.append(chosen)
        init=sum(1<<i for i in selected);greedy=int(cost[init])
        # Stronger classical baseline: deterministic best single-swap descent.
        current=init;steps=0
        while True:
            nb=[current^(1<<a)^(1<<b) for a in range(n) if current>>a&1 for b in range(n) if not current>>b&1]
            nxt=min(nb,key=lambda i:(cost[i],i))
            if cost[nxt]>=cost[current]:break
            current=nxt;steps+=1
        candidates=[]
        for g,m in itertools.product(range(4),range(4)):
            c=Circuit(n)
            for i in selected:c.x(i)
            # Prepare a feasible superposition before cost phase; otherwise
            # the diagonal layer acts on a basis state as a global phase.
            for i in range(n-1):exchange(c,i,i+1,1)
            # Same integer objective as A07, without penalty because mixer
            # preserves the feasible subspace; finite phase still aliases.
            for i in range(n):phase(c,i,-2*g*int(risk*cov[i,i]-mu[i]))
            for i in range(n):
                for j in range(i+1,n):
                    v=int(2*risk*cov[i,j]);phase(c,i,-g*v);phase(c,j,-g*v)
                    if g*v%8:c.cx(i,j);phase(c,j,g*v);c.cx(i,j)
            for i in range(n-1):exchange(c,i,i+1,m)
            a,err=checked_state(c.snapshot());p=abs(a)**2
            assert float(p[~feasible].sum())<1e-9
            # Independent vector model, exact phase and exchange on each pair.
            v=np.zeros(1<<n,complex);v[init]=1
            for i in range(n-1):
                odd=((ix>>i)^(ix>>(i+1)))&1!=0
                v[odd]=np.cos(np.pi/4)*v[odd]-1j*np.sin(np.pi/4)*v[ix[odd]^(3<<i)]
            v*=np.exp(-.5j*np.pi*g*cost)
            for i in range(n-1):
                odd=((ix>>i)^(ix>>(i+1)))&1!=0
                v[odd]=np.cos(m*np.pi/4)*v[odd]-1j*np.sin(m*np.pi/4)*v[ix[odd]^(3<<i)]
            assert abs(abs(np.vdot(v,a))**2-1)<1e-9
            best_index=int(np.flatnonzero(feasible)[np.argmax(p[feasible])])
            candidates.append(dict(g=g,m=m,expected=float(p@cost),feasible_probability=float(p[feasible].sum()),optimal_probability=float(p[feasible&(cost==opt)].sum()),most_likely_gap=int(cost[best_index]-opt),max_error=err))
        best=min(candidates,key=lambda r:r["expected"])
        rows.append(dict(n=n,seed=seed,risk=risk,optimum=opt,uniform_feasible=uniform,greedy=greedy,local_search=int(cost[current]),local_search_steps=steps,cases=len(candidates),best=best,candidates=candidates))
    return dict(scope="same 12 synthetic A07 portfolios, one finite-angle layer, greedy basis followed by feasible superposition preparation, excitation-preserving exchange mixer; exact optimum and classical swap descent; no quantum advantage, no global proof",rows=rows)

TASKS={"A07B":portfolio_refined,"A03":molecular,"A04":arithmetic,"A05":ml,"A06":optimization,"A08":risk,"A09":derivatives}
if __name__=="__main__":
    task,out=sys.argv[1:];r=TASKS[task]();r.update(task=task,record_count=len(r["rows"]))
    Path(out).write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps({"summary":r}),flush=True)

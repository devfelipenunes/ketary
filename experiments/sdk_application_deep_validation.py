"""Application deep validation: matched references, controlled defects and DX proxy.
No product runtime modifications, no physical hardware or quantum advantage.
"""
import ast,inspect,itertools,json,math,random,runpy,sys,textwrap
from pathlib import Path
import numpy as np
from qcontract import Circuit,ContractIR,Observable,ProgramIR,ExecutionPolicy
from qcontract.models import Operation
from qcontract.sdk_workflow import bind
from qcontract.execution_policy import execute
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector,Operator,Clifford,Pauli
import stim

HERE=Path(__file__).parent
def load(name):return runpy.run_path(str(HERE/name))
S=load("sdk_parallel_application_suite.py")
F=load("sdk_financial_portfolio_application.py")
C=load("sdk_compiler_validation_application.py")
L=load("sdk_logical_recovery_application.py")

def recovery():
    rows=[]
    # All unordered distinct-wire two-error combinations in a block,
    # including X/Y/Z mixed axes (not just equal-axis errors).
    for b in (2,4):
        p=L["prepare"](b);plan=L["intent"](b);flow=bind(plan)
        assert flow.verify(p).accepted
        accepted=rejected=0;total=0;clear_but_wrong=0
        for block in range(b):
            for i,j in itertools.combinations(range(7),2):
                for a,d in itertools.product("XYZ",repeat=2):
                    errors=((7*block+i,a),(7*block+j,d))
                    faulty=L["append_errors"](p,errors);r=flow.verify(faulty)
                    correction=L["decode"](r,b);fixed=L["append_errors"](faulty,correction)
                    rr=flow.verify(fixed)
                    # Independent residual Pauli commutation against frozen
                    # full state stabilizer group; phase ignored correctly.
                    x=z=0
                    for w,g in (*errors,*correction):
                        if g in "XY":x^=1<<w
                        if g in "YZ":z^=1<<w
                    expected=tuple("FAIL" if ((x&c.after.z).bit_count()+(z&c.after.x).bit_count())%2 else "PASS" for c in plan.claims)
                    got=tuple(t.verdict for t in rr.rows)
                    assert got==expected==L["stim_oracle"](fixed,plan)
                    assert flow.replay(fixed,rr.evidence).verdicts==got
                    assert rr.accepted==all(t=="PASS" for t in expected)
                    accepted+=rr.accepted;rejected+=not rr.accepted;total+=1
                    clear_but_wrong+=not rr.accepted and all(t=="PASS" for t in got[:6*b])
        rows.append(dict(blocks=b,cases=total,restored=accepted,rejected=rejected,clear_syndrome_but_logical_failure=clear_but_wrong))
    return rows

def compiler():
    rows=[]
    for n,family,seed in itertools.product((4,16,32,64),("graph","parity","random"),(71,307)):
        ref=C["source"](n,seed,family);plans=C["split_contracts"](ref);oracle=C["to_stim"](ref)
        ops=ref.operations;mid=len(ops)//2
        ix=next(i for i,o in enumerate(ops) if o.gate=="cx")
        a,b=ops[ix].wires
        tests=[
            ("internal-deletion",ops[:mid]+ops[mid+1:]),
            ("control-target-swap",ops[:ix]+(Operation("cx",(b,a)),)+ops[ix+1:]),
            ("internal-phase-insertion",ops[:mid]+(Operation("s",(0,)),)+ops[mid:]),
            ("identity-insertion",ops[:mid]+(Operation("h",(0,)),)*2+ops[mid:]),
        ]
        for kind,seq in tests:
            p=ProgramIR(n,seq);want=C["to_stim"](p)==oracle
            got,vs,ev,ms=C["check"](ref,p,plans)
            assert got==want
            if n<=16:assert (Clifford(C["to_qiskit"](p))==Clifford(C["to_qiskit"](ref)))==want
            rows.append(dict(n=n,family=family,seed=seed,mutation=kind,equivalent=want,accepted=got,claims=len(vs),evidence_bytes=sum(map(len,ev)),verify_ms=ms))
    return rows

def molecular():
    from pyscf import gto,scf,ao2mo,fci
    rows=[]
    for atom,distances,active in (("H",(.74,1.4),(0,1)),("Li",(1.6,2.5),(1,2))):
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
            exact,_=fci.direct_spin1.FCI(mol).kernel(ha,ea,2,(1,1),ecore=core)
            absorbed=fci.direct_spin1.absorb_h1e(ha,ea,2,(1,1),.5)
            mat=np.column_stack([fci.direct_spin1.contract_2e(absorbed,e.reshape(2,2),2,(1,1)).ravel() for e in np.eye(4)])+np.eye(4)*core
            assert abs(np.linalg.eigvalsh(mat)[0]-exact)<1e-8
            def score(params):
                c=Circuit(2)
                S["ry"](c,0,params[0]);c.cx(0,1);S["ry"](c,1,params[1])
                if len(params)==4:
                    S["ry"](c,0,params[2]);c.cx(1,0);S["ry"](c,1,params[3])
                a,e=S["checked_state"](c.snapshot());loss=float(np.vdot(a,mat@a).real)
                assert loss>=exact-1e-8
                return loss
            old=min(score(p) for p in itertools.product(range(8),repeat=2))
            rng=random.Random(2026);indices=rng.sample(range(4096),256)
            candidates=[score(tuple((i>>(3*j))&7 for j in range(4))) for i in indices]
            improved=min(old,*candidates)
            rows.append(dict(molecule="H2" if atom=="H" else "LiH",distance=d,exact=float(exact),baseline_gap=old-float(exact),new_ansatz_gap=min(candidates)-float(exact),incumbent_gap=improved-float(exact),evaluations=320))
    return rows

def arithmetic():
    # 4-bit increment, one clean work bit. Test full complex action on
    # every clean-ancilla input, including relative phase.
    c=Circuit(5);S["ccx"](c,0,1,4);S["ccx"](c,4,2,3);S["ccx"](c,0,1,4)
    S["ccx"](c,0,1,2);c.cx(0,1).x(0);p=c.snapshot()
    # Missing uncompute produces a detectable dirty ancilla.
    a=Circuit(5);S["ccx"](a,0,1,4);S["ccx"](a,4,2,3)
    S["ccx"](a,0,1,2);a.cx(0,1).x(0)
    cases=(("correct",p,True),("dirty-ancilla",a.snapshot(),False),
           ("phase",p.then(Circuit(5).z(0).snapshot()),False),
           ("global-phase",p.then(Circuit(5).x(0).z(0).x(0).z(0).snapshot()),True))
    target=np.zeros((32,16),complex)
    for i in range(16):target[(i+1)%16,i]=1
    rows=[]
    for name,q,want in cases:
        columns=[]
        for i in range(16):
            prep=Circuit(5)
            for w in range(4):
                if i>>w&1:prep.x(w)
            state,e=S["checked_state"](prep.snapshot().then(q));columns.append(state)
        u=np.column_stack(columns);overlap=float(abs(np.trace(target.conj().T@u))/16)
        assert (abs(overlap-1)<1e-9)==want
        assert np.max(abs(u-Operator(S["qiskit"](q)).data[:,:16]))<1e-9
        dirty=float(np.sum(abs(u[16:,:])**2)/16)
        if name=="dirty-ancilla":assert dirty>0
        rows.append(dict(case=name,accepted=want,overlap=overlap,dirty_probability=dirty,columns=16))
    return rows

def ml():
    rows=[]
    # Repeated stratified, non-overlapping input sets. Fixed hyperparameters
    # and exact target rule. The rule is a sanity upper bound, not learned.
    for seed in (19,71,307,911,2026):
        rng=np.random.default_rng(seed);ids=rng.choice(512,size=128,replace=False)
        x=((ids[:,None]>>(3*np.arange(3)))&7)
        y=np.where((x[:,0]>=4)^(x[:,1]>=4),1.,-1.)
        tr=np.concatenate([np.flatnonzero(y==v)[:48] for v in (-1,1)])
        te=np.setdiff1d(np.arange(len(x)),tr)
        assert len(te)>0 and not set(tr)&set(te)
        states=[]
        for row in x:
            c=Circuit(3)
            for i,k in enumerate(row):S["ry"](c,i,int(k))
            c.cx(0,1).cx(1,2)
            for i,k in enumerate(row):S["phase"](c,i,int(k));c.h(i)
            states.append(S["checked_state"](c.snapshot())[0])
        states=np.array(states);z=x/7
        kernels={"quantum":abs(states.conj()@states.T)**2,"linear":1+z@z.T,"rbf":np.exp(-2*np.sum((z[:,None]-z[None,:])**2,axis=2)),"polynomial":(1+z@z.T)**2}
        scores={}
        for name,k in kernels.items():
            alpha=np.linalg.solve(k[np.ix_(tr,tr)]+.1*np.eye(len(tr)),y[tr])
            scores[name]=float(np.mean(np.where(k[np.ix_(te,tr)]@alpha>=0,1.,-1.)==y[te]))
        rows.append(dict(seed=seed,train=len(tr),test=len(te),scores=scores))
    return rows

def optimization():
    rows=[]
    for n,seed in itertools.product((6,8,10),(19,71,307)):
        rng=random.Random(seed);edges=[(i,j,rng.randrange(1,5)) for i in range(n) for j in range(i+1,n) if j==i+1 or rng.random()<.2]
        ix=np.arange(1<<n);cost=np.array([sum(w for i,j,w in edges if ((s>>i)^(s>>j))&1) for s in ix]);opt=int(cost.max())
        candidates=[]
        for g,m in itertools.product(range(4),range(8)):
            c=Circuit(n)
            for i in range(n):c.h(i)
            for i,j,w in edges:c.cx(i,j);S["phase"](c,j,g*w);c.cx(i,j)
            for i in range(n):c.h(i);S["phase"](c,i,m);c.h(i)
            a,e=S["checked_state"](c.snapshot());prob=abs(a)**2;candidates.append((float(prob@cost),prob))
        best=max(candidates,key=lambda a:a[0]);p=best[1]/best[1].sum()
        # Equal post-training objective-query budget; circuit training cost
        # is separately reported, not silently treated as free.
        q=[];u=[];h=[]
        for trial in range(32):
            rr=np.random.default_rng(seed*100+trial)
            q.append(int(cost[rr.choice(len(ix),64,p=p)].max()))
            u.append(int(cost[rr.integers(0,len(ix),64)].max()))
            # Deterministic single-start greedy baseline (at most 64 queries).
            start=int(rr.integers(0,len(ix)));v=int(cost[start]);cur=start;calls=1
            while calls+n<=64:
                nb=[cur^(1<<i) for i in range(n)];calls+=n
                nxt=max(nb,key=lambda i:cost[i])
                if cost[nxt]<=v:break
                cur=nxt;v=int(cost[cur])
            h.append(v)
        rows.append(dict(n=n,seed=seed,optimum=opt,training_circuits=32,queries_per_trial=64,trials=32,qaoa_mean_best=float(np.mean(q)),uniform_mean_best=float(np.mean(u)),greedy_mean_best=float(np.mean(h))))
    return rows

def portfolio():
    rows=[]
    for n,seed,risk in itertools.product((6,8,10),(71,307),(1,2)):
        data=F["instance"](n,seed,risk);cost=data["raw"];valid=data["feasible"];ids=np.flatnonzero(valid);opt=int(cost[valid].min())
        # Original finite-angle candidate family, matched independent oracle.
        best=None
        for params in F["candidates"](seed):
            p=F["program"](data,params);a,e=S["checked_state"](p);prob=abs(a)**2
            metric=F["metrics"](data,prob)
            if best is None or metric["expected_penalized"]<best[0]:best=(metric["expected_penalized"],prob,params)
        p=best[1]/best[1].sum()
        sampled=[];uniform=[];discarded=[]
        for trial in range(32):
            r=np.random.default_rng(seed*1000+risk*100+trial)
            draw=r.choice(len(p),64,p=p);keep=draw[valid[draw]]
            sampled.append(int(cost[keep].min()-opt) if len(keep) else None)
            discarded.append(64-len(keep))
            uniform.append(int(cost[r.choice(ids,64)].min()-opt))
        # Equal 64 proposals, not equal wall time or total optimization cost.
        rows.append(dict(n=n,seed=seed,risk=risk,training_circuits=48,trials=32,proposals=64,
                         quantum_optimum_trials=sum(x==0 for x in sampled),uniform_feasible_optimum_trials=sum(x==0 for x in uniform),
                         no_feasible_trials=sum(x is None for x in sampled),mean_discarded=float(np.mean(discarded)),parameters=best[2]))
    return rows

def risk():
    rows=[]
    for n,seed in itertools.product((4,6,8),(71,307)):
        rng=np.random.default_rng(seed);k=rng.integers(1,4,size=n);loss=rng.integers(1,10,size=n)
        c=Circuit(n)
        for i,a in enumerate(k):S["ry"](c,i,int(a))
        for i in range(1,n):c.cx(0,i)
        a,e=S["checked_state"](c.snapshot());p=abs(a)**2;p/=p.sum()
        ix=np.arange(1<<n);bits=((ix[:,None]>>np.arange(n))&1)
        values=bits@loss
        for alpha in (.9,.95,.99):
            v,cv=S["tail_metrics"](values,p,alpha)
            assert cv>=v-1e-8
            stress=values+bits[:,0]*10
            sv,scv=S["tail_metrics"](stress,p,alpha)
            assert sv>=v and scv>=cv-1e-8
            empirical=[]
            for rep in range(16):
                sample=rng.choice(len(p),size=4096,p=p)
                w=np.bincount(sample,minlength=len(p))/4096
                _,est=S["tail_metrics"](values,w,alpha);empirical.append(abs(est-cv))
            rows.append(dict(n=n,seed=seed,alpha=alpha,var=v,cvar=cv,stress_var=sv,stress_cvar=scv,empirical_cvar_mae=float(np.mean(empirical)),shots=4096,repetitions=16))
    return rows

def derivatives():
    rows=[];spot=100.;up=1.25;down=.8
    for n,m,strike in itertools.product((4,6,8),(1,2,3),(80.,100.,120.)):
        prob_up=math.sin(m*math.pi/8)**2;R=prob_up*up+(1-prob_up)*down
        c=Circuit(n)
        for i in range(n):S["ry"](c,i,m)
        a,e=S["checked_state"](c.snapshot());prob=abs(a)**2
        spots=np.array([spot*up**i.bit_count()*down**(n-i.bit_count()) for i in range(1<<n)])
        call=float(prob@np.maximum(spots-strike,0)/R**n);put=float(prob@np.maximum(strike-spots,0)/R**n)
        # Independent backwards risk-neutral tree for both payoffs.
        def tree(is_call,american=False):
            def payoff(s):return max(s-strike,0) if is_call else max(strike-s,0)
            v=np.array([payoff(spot*up**i*down**(n-i)) for i in range(n+1)])
            for t in reversed(range(n)):
                v=((1-prob_up)*v[:-1]+prob_up*v[1:])/R
                if american:v=np.maximum(v,[payoff(spot*up**i*down**(t-i)) for i in range(t+1)])
            return float(v[0])
        ca=tree(True);pu=tree(False);am=tree(False,True)
        assert max(abs(call-ca),abs(put-pu),abs(call-put-(spot-strike/R**n)))<1e-9
        assert am>=pu-1e-9
        rows.append(dict(periods=n,up_probability=prob_up,strike=strike,call=call,put=put,american_put_classical=am,parity_error=abs(call-put-(spot-strike/R**n))))
    return rows

# Two authored, matched decision paths. Counts only these functions, not
# library code. The QContract variant also produces/replays evidence; we
# do NOT attribute a productivity advantage to LOC.
def qc_decide(p,plan):
    flow=bind(plan)
    r=flow.verify(p)
    replay=flow.replay(p,r.evidence)
    assert replay.status=="valid"
    return replay.verdicts

def qiskit_decide(p,plan):
    circuit=QuantumCircuit(p.width)
    for op in p.operations:getattr(circuit,op.gate)(*op.wires)
    cl=Clifford(circuit)
    result=[]
    for claim in plan.claims:
        o=claim.after
        label=("-" if o.sign else "+")+"".join("IXZY"[((o.x>>i)&1)+2*((o.z>>i)&1)] for i in reversed(range(p.width)))
        im=Pauli(label).evolve(cl,frame="h")
        if claim.domain=="state-eigen":ok=not any(im.x) and int(im.phase)==0
        else:
            before=claim.before
            x=sum(int(v)<<i for i,v in enumerate(im.x));z=sum(int(v)<<i for i,v in enumerate(im.z))
            ok=(x,z,int(im.phase))==(before.x,before.z,2*before.sign)
        result.append("PASS" if ok else "FAIL")
    return tuple(result)

def dx():
    rows=[]
    for n in (4,8,16,32):
        ref=C["source"](n,71,"graph");plans=C["split_contracts"](ref)
        for name,p in (("reference",ref),("phase-mutant",ref.then(Circuit(n).z(0).snapshot()))):
            for plan in plans:
                a=qc_decide(p,plan);b=qiskit_decide(p,plan);assert a==b
                rows.append(dict(n=n,case=name,claims=len(a),passes=a.count("PASS"),failures=a.count("FAIL")))
    for f in (qc_decide,qiskit_decide):
        s=textwrap.dedent(inspect.getsource(f));rows.append(dict(function=f.__name__,nonblank_lines=sum(bool(l.strip()) for l in s.splitlines()),ast_nodes=sum(1 for _ in ast.walk(ast.parse(s)))))
    return rows

TASKS={"A01":recovery,"A02":compiler,"A03":molecular,"A04":arithmetic,"A05":ml,"A06":optimization,"A07":portfolio,"A08":risk,"A09":derivatives,"DX":dx}
if __name__=="__main__":
    task,out=sys.argv[1:];rows=TASKS[task]()
    r=dict(task=task,record_count=len(rows),rows=rows,scope="bounded controlled application experiment, no external developer study, no hardware or financial advantage")
    Path(out).write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps({"summary":r}),flush=True)

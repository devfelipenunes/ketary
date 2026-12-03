"""Synthetic mean-variance portfolio pilot with finite-angle QAOA.
Research only; no investment advice, real-market forecast, quantum advantage,
arbitrary rotations, or exact proof of the full non-Clifford algorithm.
"""
import itertools,json,math,random,sys,time
from pathlib import Path
import numpy as np
from qcontract import Circuit,ContractIR,ProgramIR,ExecutionPolicy
from qcontract.models import Operation
from qcontract.execution_policy import execute
from qcontract.sdk_workflow import bind

def instance(n,seed,risk):
    rng=np.random.default_rng(seed)
    mu=rng.integers(1,9,size=n);f=rng.integers(-2,3,size=(3,n))
    cov=f.T@f+np.eye(n,dtype=int)
    budget=n//2
    ids=np.arange(1<<n)
    bits=((ids[:,None]>>np.arange(n))&1)
    raw=risk*np.einsum("bi,ij,bj->b",bits,cov,bits)-bits@mu
    # One violated cardinality costs more than the entire unpenalized range.
    penalty=int(raw.max()-raw.min())+1
    if penalty%2==0:penalty+=1
    energy=raw+penalty*(bits.sum(axis=1)-budget)**2
    feasible=bits.sum(axis=1)==budget
    assert np.all(feasible[energy==energy.min()])
    linear=risk*np.diag(cov)-mu+penalty*(1-2*budget)
    pair={(i,j):int(2*risk*cov[i,j]+2*penalty) for i in range(n) for j in range(i+1,n)}
    reconstructed=penalty*budget**2+bits@linear
    for (i,j),c in pair.items():reconstructed+=c*bits[:,i]*bits[:,j]
    assert np.array_equal(reconstructed,energy)
    return dict(n=n,seed=seed,risk=risk,mu=mu,cov=cov,budget=budget,bits=bits,raw=raw,energy=energy,feasible=feasible,linear=linear,pair=pair,penalty=penalty)

def phase(c,w,k):
    # Exact relative phase exp(i*pi*k/4); reduce repeated T gates.
    k=int(k)%8
    if k>4:
        for _ in range(8-k):c.tdg(w)
    else:
        for _ in range(k):c.t(w)

def cost_layer(data,g):
    c=Circuit(data["n"])
    # gamma=pi*g/2; xy=(x+y-xor)/2. Global constant omitted.
    for i,l in enumerate(data["linear"]):phase(c,i,-2*g*int(l))
    for (i,j),v in data["pair"].items():
        phase(c,i,-g*v);phase(c,j,-g*v)
        if g*v%8:
            c.cx(i,j);phase(c,j,g*v);c.cx(i,j)
    return c.snapshot()

def program(data,params):
    n=data["n"];c=Circuit(n)
    for i in range(n):c.h(i)
    for g,m in zip(params[::2],params[1::2]):
        c.extend(cost_layer(data,g))
        for i in range(n):c.h(i);phase(c,i,m);c.h(i)
    return c.snapshot()

def direct_oracle(data,params):
    # Independent cost-vector phases and exact X mixer, not gate replay.
    n=data["n"];v=np.ones(1<<n,dtype=complex)/math.sqrt(1<<n)
    ix=np.arange(1<<n)
    for g,m in zip(params[::2],params[1::2]):
        v*=np.exp(-.5j*np.pi*g*data["energy"])
        beta=m*np.pi/8
        for i in range(n):v=np.cos(beta)*v-1j*np.sin(beta)*v[ix^(1<<i)]
    return v

def phase_oracle(data,p,g):
    # Independent exhaustive computational-basis action of diagonal gadget.
    ix=np.arange(1<<data["n"]);state=ix.copy();power=np.zeros(len(ix),dtype=np.int64)
    for o in p.operations:
        if o.gate=="cx":
            i,j=o.wires;state^=((state>>i)&1)<<j
        elif o.gate in ("t","tdg"):
            power+=(1 if o.gate=="t" else -1)*((state>>o.wires[0])&1)
        else:raise ValueError("unexpected cost gate")
    want=(-2*g*(data["energy"]-data["energy"][0]))%8
    return np.array_equal(state,ix) and np.array_equal(power%8,want)

def qiskit_state(p):
    from qiskit import QuantumCircuit
    from qiskit.quantum_info import Statevector
    q=QuantumCircuit(p.width)
    for o in p.operations:getattr(q,o.gate)(*o.wires)
    return Statevector.from_instruction(q).data

def gadget_contract():
    # Independent all-input signed generator obligations for CNOT parity.
    intent=ContractIR.transitions(2,X_control=("IX","XX"),X_target=("XI","XI"),Z_control=("IZ","IZ"),Z_target=("ZZ","ZI"))
    p=Circuit(2).cx(0,1).snapshot();flow=bind(intent)
    r=flow.verify(p);assert r.accepted and r.portable_complete
    assert flow.replay(p,r.evidence).established
    bad=Circuit(2).cx(1,0).snapshot()
    assert not flow.verify(bad).accepted and not flow.replay(bad,r.evidence).established
    # This proves the parity primitive only, not the phase coefficients.
    return intent,p,r.evidence

def metrics(data,prob):
    feasible=data["feasible"];raw=data["raw"];opt=int(raw[feasible].min())
    p=float(prob[feasible].sum());p_opt=float(prob[feasible&(raw==opt)].sum())
    conditional=float(prob[feasible]@raw[feasible]/p) if p>1e-14 else None
    # Disallow infeasible outputs, even when they dominate the distribution.
    ix=np.flatnonzero(feasible);chosen=int(ix[np.argmax(prob[ix])]) if p>1e-14 else None
    return dict(expected_penalized=float(prob@data["energy"]),feasible_probability=p,optimal_probability=p_opt,conditional_objective=conditional,most_likely_feasible=chosen,objective_gap=int(raw[chosen]-opt) if chosen is not None else None)

def candidates(seed):
    yield from itertools.product(range(4),range(8))
    rng=random.Random(seed);seen=set()
    while len(seen)<16:
        p=tuple(rng.randrange(x) for x in (4,8,4,8))
        if p not in seen:seen.add(p);yield p

def run(out,local=False):
    intent,p,raw=gadget_contract()
    folder=out.parent/"finance-samples";folder.mkdir(exist_ok=True)
    (folder/"parity-contract.json").write_bytes(intent.to_json())
    (folder/"parity-program.json").write_bytes(p.to_json())
    (folder/"parity-evidence.json").write_bytes(raw)
    rows=[];summaries=[];mutants=0;external=0
    cases=itertools.product((6,8,10),(71,307),(1,2)) if not local else [(6,71,1)]
    for n,seed,risk in cases:
        data=instance(n,seed,risk)
        # Every phase parameter tested exhaustively, plus a deliberately
        # corrupted relative phase that preserves all basis populations.
        for g in range(4):
            layer=cost_layer(data,g);assert phase_oracle(data,layer,g)
            bad=layer.then(ProgramIR(n,(Operation("t",(0,)),)))
            assert not phase_oracle(data,bad,g);mutants+=1
        uniform=metrics(data,np.ones(1<<n)/(1<<n))
        start=len(rows)
        for params in candidates(seed):
            p=program(data,params);t=time.perf_counter_ns()
            result,usage=execute(p,ExecutionPolicy(backend="dense-vector"))
            qc=np.asarray(result.amplitudes);elapsed=(time.perf_counter_ns()-t)/1e6
            expected=direct_oracle(data,params)
            assert abs(float(np.vdot(qc,qc).real)-1)<1e-9
            fidelity=float(abs(np.vdot(expected,qc))**2)
            assert abs(1-fidelity)<1e-9
            m=metrics(data,abs(qc)**2)
            if not local:
                t=time.perf_counter_ns();q=qiskit_state(p);qt=(time.perf_counter_ns()-t)/1e6
                assert np.max(abs(abs(q)**2-abs(qc)**2))<1e-9 and abs(1-abs(np.vdot(q,qc))**2)<1e-9
                external+=1
            else:qt=None
            rows.append(dict(n=n,seed=seed,risk=risk,params=params,gates=len(p.operations),fidelity=fidelity,qcontract_ms=elapsed,qiskit_ms=qt,**m))
        best=min(rows[start:],key=lambda r:r["expected_penalized"])
        bestp=program(data,best["params"])
        (folder/f"{n}-{seed}-{risk}-program.json").write_bytes(bestp.to_json())
        spec={k:data[k] for k in ("n","seed","risk","budget","penalty")}
        spec.update(mu=data["mu"].tolist(),cov=data["cov"].tolist(),objective="risk*x^T cov*x-mu^T*x",exact_optimum=int(data["raw"][data["feasible"]].min()))
        (folder/f"{n}-{seed}-{risk}-model.json").write_text(json.dumps(spec,indent=2))
        summaries.append(dict(**spec,uniform=uniform,best=best))
        print(json.dumps({"instance":{"n":n,"seed":seed,"risk":risk,"best":best,"uniform":uniform,"exact_optimum":spec["exact_optimum"]}}),flush=True)
    summary=dict(instances=len(summaries),circuits=len(rows),qiskit_crosschecks=external,phase_mutants_rejected=mutants,maximum_fidelity_error=max(abs(1-r["fidelity"]) for r in rows),zero_gap_instances=sum(r["best"]["objective_gap"]==0 for r in summaries))
    out.write_text(json.dumps(dict(scope="synthetic discrete cardinality mean-variance; gamma restricted to pi/2 multiples, mixer pi/8 multiples; integer phase aliasing possible; full non-Clifford algorithm is numerically compared, not exact-certified; no quantum or investment advantage",summary=summary,instances=summaries,rows=rows),indent=2))
    print(json.dumps({"summary":summary}),flush=True)
if __name__=="__main__":run(Path(sys.argv[1]),"--local" in sys.argv)

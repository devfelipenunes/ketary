"""Post-hoc optimizer evaluation: test candidate strategy before SDK admission.
Equal unique objective-evaluation budgets and seeds; no SDK changes.
"""
import itertools,json,math,random,statistics,sys,time,runpy
from pathlib import Path
import numpy as np
from qcontract import Circuit
from qcontract.variational import RotationLibrary,minimize_grid
A=runpy.run_path(str(Path(__file__).with_name("application_suite.py")))

def require(ok,msg):
    if not ok:raise RuntimeError(msg)

def adaptive(score,dim,levels,budget,seed):
    total=levels**dim
    require(1<=budget<=total,"budget")
    initial=minimize_grid(score,dim,levels=levels,max_evaluations=max(1,budget//2),seed=seed)
    seen=dict(initial.trace);rng=random.Random(seed+104729)
    def visit(p):
        if p not in seen:seen[p]=float(score(p))
    while len(seen)<budget:
        # Joint local exploration around several incumbents; do not assume
        # smoothness or compute gradients through approximate synthesis.
        elite=sorted(seen.items(),key=lambda row:(row[1],row[0]))[:8]
        neighbors=set()
        for p,_ in elite:
            for i in range(dim):
                for delta in (1,-1,2,-2,4,-4):
                    q=list(p);q[i]=(q[i]+delta)%levels;neighbors.add(tuple(q))
            for i,j in itertools.combinations(range(dim),2):
                for di,dj in itertools.product((-1,1),repeat=2):
                    q=list(p);q[i]=(q[i]+di)%levels;q[j]=(q[j]+dj)%levels;neighbors.add(tuple(q))
        points=sorted(neighbors-seen.keys());rng.shuffle(points)
        if not points:
            # Deterministic bounded fallback over the finite grid; no
            # duplicate evaluations or unbounded rejection sampling.
            points=[p for p in itertools.product(range(levels),repeat=dim) if p not in seen]
            rng.shuffle(points)
        take=min(len(points),max(1,budget//8),budget-len(seen))
        require(take>0,"search exhausted")
        for p in points[:take]:visit(p)
    p,v=min(seen.items(),key=lambda row:(row[1],row[0]))
    return dict(parameters=p,loss=v,evaluations=len(seen),trace=list(seen.items()))

def evaluate_case(name,n,levels,ops,score_state,reference,budgets):
    rows=[]
    for budget in budgets:
        for seed in (17,31,42):
            arms={}
            for arm in (("uniform","adaptive") if seed%2 else ("adaptive","uniform")):
                def score(p):return float(score_state(A["qc_state"](n,ops(p))))
                start=time.perf_counter_ns()
                if arm=="uniform":
                    r=minimize_grid(score,4,levels=levels,max_evaluations=budget,seed=seed)
                    result=dict(parameters=r.parameters,loss=r.loss,evaluations=r.evaluations,trace=r.trace)
                else:result=adaptive(score,4,levels,budget,seed)
                result["elapsed_ns"]=time.perf_counter_ns()-start
                require(result["evaluations"]==budget and len({tuple(p) for p,_ in result["trace"]})==budget,"budget parity")
                gates=ops(result["parameters"])
                q=A["qiskit_state"](n,gates);c=A["qc_state"](n,gates);o=A["oracle"](n,gates)
                delta=float(max(np.max(abs(q-o)),np.max(abs(c-o))))
                require(delta<1e-9 and abs(score_state(q)-result["loss"])<1e-9,"winning circuit replay")
                result.update(reference_gap=result["loss"]-reference,oracle_delta=delta)
                arms[arm]=result
            rows.append(dict(case=name,budget=budget,seed=seed,arms=arms,adaptive_improvement=arms["uniform"]["loss"]-arms["adaptive"]["loss"]))
    return rows

def qaoa():
    rows=[]
    for n,edges,optimum in ((4,[(0,1),(1,2),(2,3),(3,0),(0,2)],4),(6,[(i,(i+1)%6) for i in range(6)]+[(0,3),(1,4),(2,5)],9)):
        costs=np.array([sum(((i>>a)&1)!=((i>>b)&1) for a,b in edges) for i in range(1<<n)])
        require(max(costs)==optimum,"classical optimum")
        def ops(p):
            seq=[("h",(i,)) for i in range(n)]
            for l in range(2):
                gamma,beta=p[2*l:2*l+2]
                for a,b in edges:seq += [("cx",(a,b))]+A["rz"](-gamma,b)+[("cx",(a,b))]
                for w in range(n):seq += A["rx"](beta,w)
            return seq
        rows.extend(evaluate_case(f"qaoa-{n}-p2",n,8,ops,lambda s:-float(np.dot(abs(s)**2,costs)),-optimum,(128,512,1024)))
    return rows

def lih(path):
    source=json.loads(path.read_text())
    row=next(r for r in source["rows"] if r["distance_angstrom"]==2.5)
    mat=np.array(row["matrix_ha"])
    lib=RotationLibrary(max_depth=20,max_states=32768)
    approximations=[lib.synthesize("y",k*math.pi/8,tolerance=.10).require().program for k in range(16)]
    def ops(p):
        c=Circuit(2)
        for j,k in enumerate(p):
            if j==2:c.cx(0,1)
            c.extend(approximations[k],wires=(j%2,))
        return [(o.gate,o.wires) for o in c.snapshot().operations]
    return evaluate_case("lih-2.5A-CASCI",2,16,ops,lambda s:float(np.vdot(s,mat@s).real),row["casci_ha"],(128,512,2048))

def main():
    task,out,inputs=sys.argv[1:]
    rows=qaoa() if task=="qaoa" else lih(Path(inputs)/"application-results.json")
    groups=[]
    for case,budget in sorted({(r["case"],r["budget"]) for r in rows}):
        rr=[r for r in rows if (r["case"],r["budget"])==(case,budget)]
        vals=[r["adaptive_improvement"] for r in rr]
        groups.append(dict(case=case,budget=budget,wins=sum(v>1e-10 for v in vals),ties=sum(abs(v)<=1e-10 for v in vals),losses=sum(v< -1e-10 for v in vals),median_improvement=statistics.median(vals),median_uniform_gap=statistics.median(r["arms"]["uniform"]["reference_gap"] for r in rr),median_adaptive_gap=statistics.median(r["arms"]["adaptive"]["reference_gap"] for r in rr)))
    result=dict(schema="qcontract.adaptive-budget-pilot/v1",scope="exploratory equal-budget optimizer test, three seeds; selected circuits replayed in actual Qiskit and independent NumPy; not a global optimum or production claim",task=task,groups=groups,rows=rows)
    Path(out).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(dict(task=task,groups=groups)))
if __name__=="__main__":main()

"""Installed natural variational flow on frozen molecular objective, not proof."""
import json,math,statistics,sys,time,runpy
from pathlib import Path
import numpy as np
from qcontract import ContractIR,Observable
from qcontract.models import Operation
from qcontract.execution_policy import ExecutionPolicy,execute
from qcontract.variational import RotationLibrary,Rotation,ParameterizedCircuit,optimize_variational,optimize_variational_budgeted
from qcontract.next_session import VerificationSession
A=runpy.run_path(str(Path(__file__).with_name("application_suite.py")))
def main():
    frozen,out=map(Path,sys.argv[1:]);source=json.loads(frozen.read_text())
    row=next(r for r in source["rows"] if r["distance_angstrom"]==2.5)
    mat=np.array(row["matrix_ha"])
    lib=RotationLibrary(max_depth=20,max_states=32768)
    template=ParameterizedCircuit(2,4,(Rotation("y",0,0),Rotation("y",1,1),Operation("cx",(0,1)),Rotation("y",0,2),Rotation("y",1,3)))
    angles=tuple(k*math.pi/8 for k in range(16));policy=ExecutionPolicy(backend="dense",max_support=4,max_work=100000)
    def score(state):
        s=np.asarray(state.amplitudes)
        return float(np.vdot(s,mat@s).real)
    records=[]
    for seed in (17,31,42):
        for budget in (128,512):
            for strategy in (("uniform","adaptive") if seed%2 else ("adaptive","uniform")):
                start=time.perf_counter_ns()
                r=optimize_variational(template,lib,angles,score,policy=policy,tolerance=.1,search=strategy,max_evaluations=budget,seed=seed)
                elapsed=time.perf_counter_ns()-start
                assert len(r.search.trace)==r.search.evaluations==budget
                assert len({p for p,_ in r.search.trace})==budget
                assert all(a.within_tolerance for a in r.bound.approximations)
                state,_=execute(r.bound.program,policy)
                assert abs(score(state)-r.search.loss)<1e-9
                ops=[(o.gate,o.wires) for o in r.bound.program.operations]
                delta=A["state_check"](2,ops)
                q=A["qiskit_state"](2,ops)
                assert abs(float(np.vdot(q,mat@q).real)-r.search.loss)<1e-9
                assert r.search.loss-row["casci_ha"]>=-1e-8
                records.append(dict(seed=seed,budget=budget,strategy=strategy,error_ha=r.search.loss-row["casci_ha"],parameters=r.search.parameters,values=r.values,program=r.bound.program.digest,gates=len(ops),estimated_error_bound=r.bound.estimated_error_bound,oracle_delta=delta,elapsed_ns=elapsed,trace=r.search.trace))
    # Real objective workloads: validate the exact prefix and incumbent under
    # a logical aggregate budget, not a time or physical-resource estimate.
    aggregate=[]
    qaoa_ops=[Operation("h",(w,)) for w in range(4)]
    for a,b in ((0,1),(1,2),(2,3),(3,0)):
        qaoa_ops.extend((Operation("cx",(a,b)),Rotation("z",b,0),Operation("cx",(a,b))))
    qaoa_ops.extend(Rotation("x",w,1) for w in range(4))
    qaoa=ParameterizedCircuit(4,2,tuple(qaoa_ops))
    costs=np.asarray([sum(((i>>a)&1)!=((i>>b)&1) for a,b in ((0,1),(1,2),(2,3),(3,0))) for i in range(16)])
    def qaoa_score(state):
        return -float(np.dot(np.abs(np.asarray(state.amplitudes))**2,costs))
    for name,t,objective,p in (("LiH-CAS2e2o",template,score,policy),("QAOA-ring4",qaoa,qaoa_score,ExecutionPolicy(backend="dense",max_support=16,max_work=100000))):
        for seed in (17,31,42):
            for strategy in ("uniform","adaptive"):
                kw=dict(policy=p,tolerance=.1,search=strategy,max_evaluations=32,seed=seed)
                full=optimize_variational(t,lib,angles,objective,**kw)
                bound_costs=[len(t.bind(tuple(angles[i] for i in indices),lib,tolerance=.1).program.operations)*(1<<t.width) for indices,_ in full.search.trace]
                assert all(c>0 for c in bound_costs)
                cap=sum(bound_costs[:8]);calls=[]
                def counted(state):
                    calls.append(state.program_digest)
                    return objective(state)
                partial=optimize_variational_budgeted(t,lib,angles,counted,max_total_work=cap,**kw)
                assert partial.stop_reason=="aggregate_work" and partial.work==cap
                assert partial.result.search.trace==full.search.trace[:8] and len(calls)==8
                assert not partial.result.search.complete
                assert partial.result.search.loss==min(loss for _,loss in full.search.trace[:8])
                replay,_=execute(partial.result.bound.program,p)
                assert abs(objective(replay)-partial.result.search.loss)<1e-9
                ops=[(o.gate,o.wires) for o in partial.result.bound.program.operations]
                delta=A["state_check"](t.width,ops)
                q=A["qiskit_state"](t.width,ops)
                if name=="LiH-CAS2e2o":oracle=float(np.vdot(q,mat@q).real)
                else:oracle=-float(np.dot(abs(q)**2,costs))
                assert abs(oracle-partial.result.search.loss)<1e-9
                aggregate.append(dict(workload=name,seed=seed,strategy=strategy,cap=cap,work=partial.work,evaluations=len(calls),full_work=sum(bound_costs),full_loss=full.search.loss,partial_loss=partial.result.search.loss,oracle_delta=delta,stop=partial.stop_reason))
    # Separate exact Clifford lifecycle: the optimized program is independently
    # rechecked against the original intent, not trusted because of low loss.
    t=ParameterizedCircuit(1,1,(Rotation("y",0,0),))
    intent=ContractIR.states(1,negative="-Z")
    result=optimize_variational(t,lib,(0.,math.pi),lambda state:state.expectation(Observable.from_label("Z")),policy=policy,tolerance=1e-10,synthesis="shortest",max_evaluations=2)
    flow=VerificationSession().bind(intent)
    report=flow.verify(result.bound.program).require(evidence=True)
    assert report.accepted and report.portable_evidence_complete
    flow.run(flow.compile(result.bound.program))
    result=dict(schema="qcontract.variational-natural-flow/v1",scope="12 matched LiH CAS(2e,2o) numerical runs; separate exact Clifford verification control; no proof of energy or optimization globality",rows=records,aggregate_controls=aggregate,clifford_control=dict(accepted=report.accepted,portable=report.portable_evidence_complete))
    out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(dict(rows=[{k:v for k,v in r.items() if k!="trace"} for r in records],aggregate_controls=aggregate,clifford_control=result["clifford_control"])))
if __name__=="__main__":main()

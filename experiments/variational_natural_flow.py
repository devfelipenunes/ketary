"""Installed natural variational flow on frozen molecular objective, not proof."""
import json,math,statistics,sys,time,runpy
from pathlib import Path
import numpy as np
from qcontract import ContractIR,Observable
from qcontract.models import Operation
from qcontract.execution_policy import ExecutionPolicy,execute
from qcontract.variational import RotationLibrary,Rotation,ParameterizedCircuit,optimize_variational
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
    # Separate exact Clifford lifecycle: the optimized program is independently
    # rechecked against the original intent, not trusted because of low loss.
    t=ParameterizedCircuit(1,1,(Rotation("y",0,0),))
    intent=ContractIR.states(1,negative="-Z")
    result=optimize_variational(t,lib,(0.,math.pi),lambda state:state.expectation(Observable.from_label("Z")),policy=policy,tolerance=1e-10,synthesis="shortest",max_evaluations=2)
    flow=VerificationSession().bind(intent)
    report=flow.verify(result.bound.program).require(evidence=True)
    assert report.accepted and report.portable_evidence_complete
    flow.run(flow.compile(result.bound.program))
    result=dict(schema="qcontract.variational-natural-flow/v1",scope="12 matched LiH CAS(2e,2o) numerical runs; separate exact Clifford verification control; no proof of energy or optimization globality",rows=records,clifford_control=dict(accepted=report.accepted,portable=report.portable_evidence_complete))
    out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(dict(rows=[{k:v for k,v in r.items() if k!="trace"} for r in records],clifford_control=result["clifford_control"])))
if __name__=="__main__":main()

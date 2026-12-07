"""Automated first-use task sequence; no human or agent results."""
import json,time,sys
from pathlib import Path
from qcontract import Circuit,ContractIR,ExecutionPolicy
from qcontract.sdk_workflow import bind,SDKPolicy

def main():
    phases=[]
    def timed(name,f):
        t=time.perf_counter_ns();v=f();phases.append({"task":name,"elapsed_ns":time.perf_counter_ns()-t,"outcome":"PASS"});return v
    intent=timed("declare intent",lambda:ContractIR.states(2,xx="XX",zz="ZZ"))
    p=timed("construct circuit",lambda:Circuit(2).h(0).cx(0,1).snapshot())
    w=bind(intent)
    r=timed("verify and evidence",lambda:w.verify(p).require(portable=True))
    assert timed("independent replay",lambda:w.replay(p,r.evidence)).established
    m=Circuit.from_program(p).z(0).snapshot()
    negative=timed("phase defect",lambda:w.verify(m))
    assert [x.verdict for x in negative.rows]==["FAIL","PASS"]
    assert not timed("mismatched evidence",lambda:w.replay(m,r.evidence)).established
    u=Circuit(1).t(0).h(0).t(0).snapshot()
    unknown=timed("unsupported",lambda:bind(ContractIR.transitions(1,z=("Z","Z"))).verify(u))
    assert not unknown.accepted and unknown.rows[0].verdict=="UNSUPPORTED"
    low=timed("budget exhaustion",lambda:bind(intent,policy=SDKPolicy(max_work=1)).verify(p))
    assert not low.accepted and any(x.verdict=="INCONCLUSIVE" for x in low.rows)
    assert not timed("tampered evidence",lambda:w.replay(p,r.evidence+b" ")).established
    verified,result,_=timed("checked numerical execution",lambda:w.run(p,execution_policy=ExecutionPolicy(backend="dense")))
    assert verified.accepted and abs(result.probabilities()[0]-.5)<1e-10
    Path("quality-dx.json").write_text(json.dumps({"python":sys.version,"tasks":phases,"human_participants":0,"agent_trials":0,"scope":"automated installed-wheel task timings; excludes installation and human effort"},indent=2),encoding="utf-8")
    print({"tasks":len(phases),"controls":"PASS","human_participants":0})
if __name__=="__main__":main()

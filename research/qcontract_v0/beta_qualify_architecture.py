"""Installed baseline/simplified compatibility ledger, separate from Alpha."""
import hashlib, inspect, json, os
from qcontract import Circuit,ContractIR,Observable,state_eigen,transition
from qcontract.authoring_pilot import transition as t, state_eigen as s
from qcontract.contracts import Claim
from qcontract.sdk_workflow import bind
import qcontract

def run():
    assert t is transition and s is state_eigen
    rows=[]
    for n in (1,2,5,16):
        p=Circuit(n).h(0).snapshot()
        for label in ("I"*(n-1)+"X","I"*(n-1)+"Z","-"+"I"*(n-1)+"Y"):
            obs=Observable.from_label(label)
            for x in (label,obs):
                direct=Claim("c","state-eigen",obs)
                assert s("c",observable=x)==direct
                assert ContractIR.states(n,c=x).claims==(direct,)
                direct_t=Claim("c","transition",obs,obs)
                assert t("c",before=x,after=x)==direct_t
                intent=ContractIR.transitions(n,c=(x,x))
                assert intent.claims==(direct_t,)
                flow=bind(intent);report=flow.verify(p)
                replay=flow.replay(p,report.evidence)
                assert replay.status=="valid"
                rows.append({"plan":intent.to_json().hex(),"digest":intent.digest,
                             "verdicts":[r.verdict for r in report.rows],
                             "evidence_sha256":hashlib.sha256(report.evidence).hexdigest()})
    errors=[]
    for f in (lambda:s("x",observable="A"),lambda:t("x",before="Z",after="XX"),lambda:s("",observable="Z"),lambda:ContractIR.transitions(1,x=["Z","Z"]),lambda:ContractIR.states(1,x=42)):
        try:f()
        except (TypeError,ValueError) as e:errors.append([type(e).__name__,str(e)])
        else:raise RuntimeError("Invalid input admitted")
    data={"exports":qcontract.__all__,"signatures":[str(inspect.signature(f)) for f in (t,s,ContractIR.states,ContractIR.transitions)],"rows":rows,"errors":errors}
    print(json.dumps(data,sort_keys=True))
if __name__=="__main__":run()

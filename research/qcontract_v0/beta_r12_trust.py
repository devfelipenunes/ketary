"""Internal trust-boundary controls for report identity and fail-closed execution."""
import json
from qcontract import Circuit,ContractIR,transition,ExecutionPolicy
from qcontract.sdk_workflow import bind,SDKPolicy
def main():
    p=Circuit(2).h(0).cx(0,1).snapshot()
    intent=ContractIR(2,(transition("correlation",before="IZ",after="XX"),))
    f=bind(intent);r=f.verify(p);r.require(portable=True)
    assert f.replay(p,r.evidence).established
    bad=Circuit(2).h(0).snapshot()
    other=bind(ContractIR(2,(transition("different",before="IZ",after="XX"),)))
    low=bind(intent,policy=SDKPolicy(max_work=1))
    assert not f.replay(bad,r.evidence).established
    assert not other.replay(p,r.evidence).established
    assert not low.replay(p,r.evidence).established
    assert not f.replay(p,r.evidence+b" ").established
    for flow,program in ((f,bad),(low,p)):
        try:flow.run(program,execution_policy=ExecutionPolicy())
        except ValueError:pass
        else:raise AssertionError("unestablished execution")
    print(json.dumps({"scope":"internal identity and budget regression; no independent soundness or security approval","negative_controls":6}))
if __name__=="__main__":main()

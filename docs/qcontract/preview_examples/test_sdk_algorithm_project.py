"""Complete Bernstein-Vazirani project in the admitted ideal model.

Frozen intent is authored before implementation. Sample only after verified
execution. Oracle correctness is checked for the chosen secret, not unknown
hardware behavior or arbitrary oracle code.
"""
import pytest
from qcontract import Circuit,ContractIR,ExecutionPolicy,Observable
from qcontract.sdk_workflow import bind,SDKPolicy

@pytest.mark.parametrize("n,secret",[(3,0),(3,1),(3,5),(3,7),(7,0),(7,21),(7,73),(7,127)])
def test_bernstein_vazirani_project(n,secret):
    width=n+1
    def label(w,axis,negative=False):
        axes=["I"]*width;axes[width-1-w]=axis
        return ("-" if negative else "")+"".join(axes)
    # The stabilizers uniquely specify the output product state.
    properties={f"bit_{i}":label(i,"Z",bool(secret&(1<<i))) for i in range(n)}
    properties["phase_ancilla"]=label(n,"X",True)
    intent=ContractIR.states(width,**properties)
    workflow=bind(intent,policy=SDKPolicy(max_work=100000))
    c=Circuit(width).x(n).h(n)
    for i in range(n):c.h(i)
    for i in range(n):
        if secret&(1<<i):c.cx(i,n)
    for i in range(n):c.h(i)
    p=c.snapshot()
    report,result,usage=workflow.run(p,execution_policy=ExecutionPolicy(backend="dense"))
    assert workflow.replay(p,report.evidence).established
    # Independent analytical oracle: only |secret> on data, |-> on ancilla.
    probs=result.probabilities()
    assert abs(probs[secret]-.5)<1e-10 and abs(probs[secret+(1<<n)]-.5)<1e-10
    assert abs(sum(probs)-1)<1e-10
    samples=result.sample(128,seed=19)
    assert all(int(bits[1:],2)==secret for bits in samples)
    assert sum(samples.values())==128
    bad=c.x(0).snapshot()
    assert workflow.explain(bad)[0]["verdict"]=="FAIL"
    with pytest.raises(ValueError):workflow.run(bad,execution_policy=ExecutionPolicy(backend="dense"))

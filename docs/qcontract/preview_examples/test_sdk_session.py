import pytest
from qcontract import Circuit,ContractIR,ExecutionPolicy,Observable,transition,verify
from qcontract.models import Operation,ProgramIR
from qcontract.domains import NamedDomain,Equivalent,Reference
from qcontract.sdk_session import SDKSession
from qcontract.compact_evidence import check_compact

def test_sdk_opt_in_and_portable():
    p=Circuit(2).h(0).cx(0,1).snapshot()
    intent=ContractIR.states(2,xx="XX",zz="ZZ")
    s=SDKSession();r=s.verify(p,intent,portable=True,max_work=4)
    assert r.require(portable=True).portable_complete
    assert check_compact(p,intent,r.evidence).verdicts==("PASS","PASS")
    assert s.verify(p,intent,max_work=3).rows[0].verdict=="INCONCLUSIVE"
    report,result,usage=s.execute_verified(p,intent,execution_policy=ExecutionPolicy(backend="dense"))
    assert report.program_digest==result.program_digest
    bad=Circuit.from_program(p).x(0).snapshot()
    with pytest.raises(ValueError):s.execute_verified(bad,intent,execution_policy=ExecutionPolicy(backend="dense"))

def test_sdk_specialized_reference_and_scope():
    p=Circuit(2).t(0).snapshot();ref=Circuit(2).t(0).snapshot()
    plan=ContractIR(2,(transition("z",before="IZ",after="IZ"),NamedDomain("eq",Equivalent(Reference(2,ref.digest)))))
    s=SDKSession();r=s.verify(p,plan,references={ref.digest:ref})
    assert r.accepted and not r.portable_complete
    assert [x.route for x in r.rows]==["structured-t","residual-diagonal"]
    with pytest.raises(ValueError):r.require(portable=True)
    with pytest.raises(ValueError):s.verify(p,plan)
    # Legacy route retains previous unsupported semantics.
    assert verify(p,ContractIR(2,(plan.claims[0],)))[0].status=="UNSUPPORTED"
    with pytest.raises(ValueError):s.execute_verified(p,plan,references={ref.digest:ref},execution_policy=ExecutionPolicy(backend="dense"))
    assert s.verify(p,plan,max_work=1,references={ref.digest:ref}).rows[0].verdict=="INCONCLUSIVE"

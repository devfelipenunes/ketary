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
    checked,result,usage=s.execute_verified(p,plan,references={ref.digest:ref},execution_policy=ExecutionPolicy(backend="dense"))
    assert checked.portable_complete and result.program_digest==p.digest
    assert s.verify(p,plan,max_work=1,references={ref.digest:ref}).rows[0].verdict=="INCONCLUSIVE"

def test_specialized_portable_mixed_and_blocked():
    from qcontract.specialized_evidence import check_specialized
    p=Circuit(2).t(0).t(0).snapshot();ref=Circuit(2).s(0).snapshot()
    plan=ContractIR(2,(transition("z",before="IZ",after="IZ"),NamedDomain("eq",Equivalent(Reference(2,ref.digest)))))
    refs={ref.digest:ref};s=SDKSession()
    r=s.verify(p,plan,portable=True,references=refs,max_work=100)
    assert r.require(portable=True).portable_complete
    assert check_specialized(p,plan,r.evidence,references=refs,max_work=100).verdicts==("PASS","PASS")
    assert [x.work for x in r.rows]==list(check_specialized(p,plan,r.evidence,references=refs,max_work=100).work)
    low=s.verify(p,plan,portable=True,references=refs,max_work=1)
    assert not low.accepted and not low.portable_complete
    with pytest.raises(ValueError):low.require(portable=True)
    with pytest.raises(ValueError):s.verify(p,plan,portable=True,interval=256,references=refs)
    with pytest.raises(ValueError):s.verify(p,plan,references={ref.digest:ref,p.digest:p})

def test_portable_large_structured_and_equivalence():
    p=ProgramIR(1024,(Operation("t",(0,)),)*100000)
    ref=ProgramIR(1024)
    z=Observable(1024,0,1)
    plan=ContractIR(1024,(transition("commute",before=z,after=z),NamedDomain("equivalent",Equivalent(Reference(1024,ref.digest)))))
    r=SDKSession().verify(p,plan,portable=True,references={ref.digest:ref},max_work=500000)
    assert r.require(portable=True).portable_complete and len(r.evidence)<1024

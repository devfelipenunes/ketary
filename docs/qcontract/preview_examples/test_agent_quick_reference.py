from qcontract import Circuit,ContractIR,Observable
from qcontract.next_session import VerificationSession
from qcontract.execution_policy import ExecutionPolicy,execute

def test_documented_agent_lifecycle():
    intent=ContractIR.states(2,XX="XX",ZZ="ZZ")
    flow=VerificationSession().bind(intent)
    program=Circuit(2).h(0).cx(0,1).snapshot()
    flow.verify(program).require(evidence=True)
    result=flow.run(flow.compile(program))
    assert result.expectation(Observable.from_label("ZZ"))>0.999999
    faulty=Circuit.from_program(program).z(0).snapshot()
    rows=flow.explain(faulty)
    assert rows[0].status=="FAIL" and rows[1].status=="PASS"
    fixed=Circuit.from_program(faulty).z(0).snapshot()
    assert flow.verify(fixed).accepted
    p=Circuit(2).h(0).t(0).cx(0,1).snapshot()
    state,usage=execute(p,ExecutionPolicy(max_support=4,max_work=1000))
    assert state.expectation(Observable.from_label("ZZ"))>0.999999

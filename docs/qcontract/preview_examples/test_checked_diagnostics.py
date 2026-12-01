"""Installed public API diagnostics, no changes to mathematical admission."""
import pytest
from qcontract import Circuit, ContractIR, Observable, state_eigen, verify, compile_checked, run_checked

def intent():
    return ContractIR(2,tuple(state_eigen(x,observable=Observable.from_label(x)) for x in ("XX","ZZ")))

@pytest.mark.parametrize("program,limit,status,names,route",[
    (Circuit(2).h(0).cx(0,1).z(0).snapshot(),2_000_000,"FAIL",("XX",),"wide-clifford"),
    (Circuit(2).h(0).cx(0,1).snapshot(),1,"INCONCLUSIVE",("XX","ZZ"),"wide-clifford"),
    (Circuit(2).t(0).snapshot(),2_000_000,"UNSUPPORTED",("XX","ZZ"),"unsupported"),
])
def test_compile_reports_existing_failed_obligations(program,limit,status,names,route):
    plan=intent()
    results=verify(program,plan,max_work=limit)
    assert tuple(r.name for r in results if r.status!="PASS")==names
    assert all(r.status==status for r in results if r.status!="PASS")
    with pytest.raises(ValueError,match="contract not established") as error:
        compile_checked(program,plan,max_work=limit)
    message=str(error.value)
    assert "source verification" in message
    assert f"route={route}" in message
    assert f"quota={limit//2}]" in message
    assert all(f"{name!r}={status}" in message for name in names)
    assert all(f"{r.name!r}=" not in message for r in results if r.status=="PASS")

def test_checked_run_distinguishes_execution_quota():
    plan=intent()
    source=Circuit(2).h(0).cx(0,1).h(1).h(1).snapshot()
    artifact=compile_checked(source,plan)
    assert len(artifact.program.operations)==2
    assert [r.status for r in verify(artifact.program,plan)]==["PASS","PASS"]
    run_checked(artifact,plan)
    with pytest.raises(ValueError,match="execution verification") as error:
        run_checked(artifact,plan,max_work=1)
    assert "'XX'=INCONCLUSIVE" in str(error.value) and "'ZZ'=INCONCLUSIVE" in str(error.value)
    assert "quota=0]" in str(error.value)

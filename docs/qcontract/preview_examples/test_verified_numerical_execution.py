import pytest
from qcontract import Circuit, ContractIR, ExecutionPolicy
from qcontract.next_session import VerificationSession
from qcontract.execution_policy import execute
from qcontract.sparse_backend import ResourceLimit

def test_core_checked_source_execution():
    p=Circuit(2).h(0).cx(0,1).snapshot()
    plan=ContractIR.states(2,XX="XX",ZZ="ZZ")
    s=VerificationSession()
    for backend in ("sparse","dense"):
        policy=ExecutionPolicy(backend=backend)
        r=s.execute_verified(p,plan,engine="wide-clifford",require_portable=True,execution_policy=policy)
        assert r.report.accepted and r.report.portable_evidence_complete
        assert (r.result,r.usage)==execute(p,policy)
    with pytest.raises(ValueError,match="FAIL"):
        s.execute_verified(Circuit.from_program(p).z(0).snapshot(),plan,engine="wide-clifford",require_portable=True,execution_policy=policy)
    with pytest.raises(ResourceLimit):
        s.execute_verified(p,plan,engine="wide-clifford",require_portable=True,execution_policy=ExecutionPolicy(max_support=1))

def test_no_native_opt_in_or_silent_fallback():
    s=VerificationSession()
    p=Circuit(2).h(0).t(0).cx(0,1).snapshot()
    plan=ContractIR.states(2,paired="ZZ")
    policy=ExecutionPolicy()
    with pytest.raises(ValueError,match="BLOCKED"):
        s.execute_verified(p,plan,engine="native",require_portable=False,execution_policy=policy)
    with pytest.raises(ValueError,match="UNSUPPORTED"):
        s.execute_verified(p,plan,engine="wide-clifford",require_portable=False,execution_policy=policy)
    with pytest.raises(TypeError):
        s.execute_verified(p,plan,engine="native",require_portable=1,execution_policy=policy)

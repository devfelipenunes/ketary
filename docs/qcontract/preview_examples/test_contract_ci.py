import pytest
from qcontract_v0_preview import Circuit,Observable,ContractIR,state_eigen
from qcontract_v0_preview.portable_report import check_report
from .contract_ci import verify_required

def test_ci_contract(tmp_path):
    x=Observable.from_label("XX")
    intent=ContractIR(2,(state_eigen("X correlation",observable=x),))
    program=Circuit(2).h(0).cx(0,1).snapshot()
    out=tmp_path/"report.json"
    assert verify_required(program,intent,out).status=="valid"
    wrong=Circuit(2).h(0).cx(0,1).z(0).snapshot()
    with pytest.raises(AssertionError):verify_required(wrong,intent,out)
    assert check_report(wrong,intent,out.read_bytes()).rows[0].verdict=="FAIL"
    with pytest.raises(AssertionError):verify_required(program,intent,out,max_work=1)
    assert check_report(program,intent,out.read_bytes()).status=="partial"
    unsupported=Circuit(2).t(0).snapshot()
    with pytest.raises(AssertionError):verify_required(unsupported,intent,out)
    assert check_report(unsupported,intent,out.read_bytes()).status=="partial"

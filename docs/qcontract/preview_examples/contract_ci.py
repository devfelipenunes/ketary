"""Downstream CI example: freeze intent, require an independently replayed PASS."""
from pathlib import Path
from qcontract_v0_preview import ProgramIR, ContractIR
from qcontract_v0_preview.portable_report import make_report, check_report

def verify_required(program: ProgramIR, intent: ContractIR, output: Path, *, max_work=2_000_000):
    """Always preserve produced evidence, then fail closed if not established."""
    raw=make_report(program,intent,max_work=max_work)
    output.write_bytes(raw)
    checked=check_report(program,intent,raw,max_work=max_work)
    if checked.status!="valid" or any(row.verdict!="PASS" for row in checked.rows):
        raise AssertionError("required claims not independently established; see "+str(output))
    return checked

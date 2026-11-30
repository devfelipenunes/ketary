"""Stage only the canonical research source modules into an isolated preview wheel."""
from pathlib import Path
import shutil
import sys

SOURCE=Path(__file__).resolve().parent
MODULES=("models","contracts","domains","authoring_pilot","quality_pilot","bridge",
         "wide_clifford","engine_selection","portable_clifford","composed_evidence",
         "reference_backend","sparse_backend","checked_rewrite","approximate_bounds","certified_pauli","portable_report","verification_summary","evidence_envelope","clean_modules","finite_phase","qiskit_adapter","execution_policy","isolated_verify","preview","preview_cli")
def main():
    target=Path(sys.argv[1]).resolve()
    target.mkdir(parents=True,exist_ok=False)
    package=target/"qcontract_v0_preview"
    package.mkdir()
    for module in MODULES:
        shutil.copyfile(SOURCE/(module+".py"),package/(module+".py"))
    (package/"__init__.py").write_text(
        "from .preview import (ProgramIR, Observable, ContractIR, Circuit, transition, state_eigen, resources, ResourceLimits, ExecutionPolicy, verify, compile_checked, run_checked)\n",encoding="utf-8")
    (package/"py.typed").touch()
    shutil.copyfile(SOURCE/"preview-pyproject.toml",target/"pyproject.toml")
    shutil.copyfile(SOURCE.parents[1]/"LICENSE",target/"LICENSE")
if __name__=="__main__":main()

"""Copy the authoritative package into a clean build directory for legacy CI.

The package metadata, license and Python source have one owner. Do not
copy arbitrary generated files or historical research into the wheel.
"""
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "packages/qcontract-core"
SOURCE = PROJECT / "src/qcontract"
MODULES = ("approximate_bounds", "authoring_pilot", "bridge", "certified_pauli", "checked_rewrite", "clean_modules", "composed_evidence", "contracts", "domains", "engine_selection", "evidence_envelope", "execution_policy", "finite_phase", "isolated_verify", "models", "portable_clifford", "portable_report", "preview", "preview_cli", "qiskit_adapter", "quality_pilot", "reference_backend", "sparse_backend", "verification_summary", "wide_clifford", "_next_prepared", "_next_composition", "next_session", "variational", "compact_evidence", "structured_t", "residual_equivalence", "sdk_session", "sdk_admission", "specialized_evidence", "sdk_workflow", "experimental_binary", "experimental_replay_pool")

def main():
    target = Path(sys.argv[1]).resolve()
    target.mkdir(parents=True, exist_ok=False)
    package = target / "src/qcontract"
    package.mkdir(parents=True)
    for name in (*[m + ".py" for m in MODULES], "__init__.py", "py.typed"):
        shutil.copyfile(SOURCE / name, package / name)
    for name in ("pyproject.toml", "LICENSE", "README.md"):
        shutil.copyfile(PROJECT / name, target / name)

if __name__ == "__main__":
    main()

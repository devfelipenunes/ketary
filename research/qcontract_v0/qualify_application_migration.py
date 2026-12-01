"""Re-execute all 25 legacy application intents with independent ProgramIR preparation.

This is bridge migration parity, not native-only authoring or independent
verification of every contract. Retain all failures; do not relax fixtures.
"""
import json
import pathlib
import runpy
import sys
from unittest.mock import patch

import _qcontract_native_api as qcontract
from qcontract.qiskit_adapter import from_qiskit
from qcontract.bridge import prepare_program

ROOT = pathlib.Path(__file__).resolve().parents[2] / "docs/qcontract/applications"
GROUPS = (
    ("communication.py", ("ghz_distribution","graph_resource","dense_coding","branch_audit","partition_audit"), "contract-application-portfolio.json"),
    ("logic_and_models.py", ("teleportation","parity_workspace","compiler_rewrite","hamiltonian_mapping","noise_transfer"), "contract-application-portfolio.json"),
    ("fourier_search.py", ("fourier","phase_estimation","grover","deutsch_jozsa"), "contract-algorithm-suite.json"),
    ("arithmetic_and_qec.py", ("half_adder","incrementer","random_bit_preparation","five_qubit_code"), "contract-algorithm-suite.json"),
    ("advanced_workloads.py", ("period_finding","quantum_walk","phase_kickback","syndrome_readout","conditional_router","reversible_comparator"), "contract-algorithm-suite.json"),
    ("finite_error_audit.py", ("audit",), "finite-error-application.json"),
)

def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",",":"), allow_nan=False)

def main():
    assert sys.flags.isolated
    import qcontract as qcontract_v0_preview
    for mod in (qcontract,qcontract_v0_preview):
        assert pathlib.Path(mod.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve())
    folder = pathlib.Path(sys.argv[1])
    rows = []
    legacy_prepare = qcontract.prepare
    for filename,names,report in GROUPS:
        baseline = json.loads((folder/report).read_text(encoding="utf-8"))
        for name in names:
            prepared = []
            def migrated_prepare(circuit):
                p = from_qiskit(circuit)
                old = legacy_prepare(circuit)
                new = prepare_program(p)
                if old.snapshot_id != new.snapshot_id:
                    raise AssertionError("prepared snapshot mismatch")
                prepared.append({"program":p.digest,"width":p.width,"operations":len(p.operations)})
                return new
            expected = baseline if name == "audit" else baseline["results"][name]
            row = {"application":name if name!="audit" else "finite_error_audit",
                   "source":filename,"baseline":report,"expected_cases":len(expected["cases"])}
            try:
                with patch.object(qcontract,"prepare",migrated_prepare):
                    scope = runpy.run_path(str(ROOT/filename))
                    observed = scope[name]()
                if not prepared:
                    raise AssertionError("no ProgramIR preparation exercised")
                if canonical(observed) != canonical(expected):
                    raise AssertionError("full application report mismatch")
                row.update(status="matched",observed_cases=len(observed["cases"]))
            except Exception as exc:
                row.update(status="not-matched",error=f"{type(exc).__name__}: {exc}")
            row["preparations"] = prepared
            rows.append(row)
    matched = sum(r["status"]=="matched" for r in rows)
    result = {"scope":"legacy authored applications, independent ProgramIR packed preparation, same existing contracts and oracles; not a full independent Python API migration",
              "applications":len(rows),"matched":matched,
              "expected_cases":sum(r["expected_cases"] for r in rows),"results":rows}
    print(json.dumps(result,indent=2,allow_nan=False))
    if len(rows)!=25 or result["expected_cases"]!=157 or matched!=25:
        raise SystemExit(1)

if __name__ == "__main__":
    main()

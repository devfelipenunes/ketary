"""R05/R06: scope-matched contract quality and diagnostic controls.

Author-created fixtures, not a user study or claim of superiority.
For a unitary on two wires the four conjugated Pauli generators fix
the operator up to a global phase; two Z generators only constrain
computational-basis populations.
"""
import json
import pathlib
import sys

import numpy as np
import _qcontract_native_api as qcontract
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator, Pauli as MatrixPauli
from _qcontract_native_api import Plan, prepare, transition


# Names, input observable A, output observable B for U† B U = A.
OBLIGATIONS = (
    ("Preserve control Z", "IZ", "IZ"),
    ("Propagate target Z", "ZZ", "ZI"),
    ("Propagate control X", "XX", "IX"),
    ("Preserve target X", "XI", "XI"),
)
# Frozen expected decisions: (weak Z-only, complete generator contract).
CASES = (
    ("reference", (("cx", 0, 1),), True, True),
    ("allowed_X_pair", (("x", 1), ("cx", 0, 1), ("x", 1)), True, True),
    ("allowed_H_pair", (("cx", 0, 1), ("h", 0), ("h", 0)), True, True),
    ("missing_control", (), False, False),
    ("reversed_control", (("cx", 1, 0),), False, False),
    ("phase_Z_control", (("cx", 0, 1), ("z", 0)), True, False),
    ("phase_Z_target", (("cx", 0, 1), ("z", 1)), True, False),
    ("phase_T_control", (("cx", 0, 1), ("t", 0)), True, False),
    ("wrong_output_X", (("cx", 0, 1), ("x", 1)), False, False),
    ("wrong_basis_H", (("cx", 0, 1), ("h", 1)), False, False),
)


def main():
    assert sys.flags.isolated and qcontract.__version__ == "0.1.0a3"
    assert pathlib.Path(qcontract.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve())
    specifications = tuple(transition(name, before=a, after=b) for name, a, b in OBLIGATIONS)
    weak, full = Plan(specifications[:2]), Plan(specifications)
    target = np.zeros((4, 4), dtype=complex)
    for k in range(4):
        target[k ^ ((k & 1) << 1), k] = 1
    rows = []
    for name, gates, weak_expected, full_expected in CASES:
        c = QuantumCircuit(2)
        for gate, *wires in gates:
            getattr(c, gate)(*wires)
        matrix = Operator(c).data
        numeric_basis = bool(np.allclose(abs(matrix)**2, abs(target)**2, rtol=0, atol=1e-12))
        phase = np.vdot(target, matrix) / 4
        numeric_unitary = bool(np.isclose(abs(phase), 1, rtol=0, atol=1e-12)
                               and np.allclose(matrix, phase*target, rtol=0, atol=1e-12))
        assert (numeric_basis, numeric_unitary) == (weak_expected, full_expected)
        numeric_status = tuple("PASS" if np.allclose(matrix.conj().T @ MatrixPauli(b).to_matrix() @ matrix,
                                                     MatrixPauli(a).to_matrix(), rtol=0, atol=1e-12)
                               else "FAIL" for _, a, b in OBLIGATIONS)
        p = prepare(c)
        weak_report = weak.verify(p)
        full_report = full.verify(p)
        observed = tuple(result.status for _, result in full_report.results)
        assert observed == numeric_status, (name, observed, numeric_status)
        assert tuple(result.status for _, result in weak_report.results) == observed[:2]
        assert (weak_report.passed, full_report.passed) == (weak_expected, full_expected)
        bounded = full.verify(p, max_work=1)
        assert all(result.status == "INCONCLUSIVE" for _, result in bounded.results)
        rows.append({"case": name, "gates": gates, "basis_population_test": numeric_basis,
                     "numeric_full_operator": numeric_unitary, "weak_pass": weak_report.passed,
                     "full_pass": full_report.passed, "statuses": observed,
                     "refuted_properties": [o[0] for o, s in zip(OBLIGATIONS, observed) if s == "FAIL"],
                     "reports": full_report.explain(), "zero_quota_reports": bounded.explain()})
    defects = [row for row in rows if not row["numeric_full_operator"]]
    allowed = [row for row in rows if row["numeric_full_operator"]]
    weak_detected = sum(not row["weak_pass"] for row in defects)
    full_detected = sum(not row["full_pass"] for row in defects)
    assert (len(defects), weak_detected, full_detected, len(allowed)) == (7, 4, 7, 3)
    print(json.dumps({"scope": "authored two-wire ideal unitary controls; phase-insensitive full action",
                      "cases": rows, "defects": len(defects),
                      "weak_detected": weak_detected, "full_detected": full_detected,
                      "accepted_valid_variants": len(allowed),
                      "warning": "Full numeric operator test is an equally strong baseline here. No claim of unique detection or root-cause inference."},
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

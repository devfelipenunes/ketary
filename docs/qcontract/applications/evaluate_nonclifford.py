"""R02/R03: bounded phase-GHZ controls with an independent analytic oracle.

This measures decision coverage under logical work budgets, not host performance.
A phase error can satisfy ZZ while violating global X. Positive cases include
non-Clifford rewrites; non-decisions are recorded, not counted as successes.
"""
import json
import pathlib
import sys
import time

import numpy as np
import _qcontract_native_api as qcontract
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector, Pauli
from _qcontract_native_api import Plan, pauli_on, prepare, zero_input


WIDTHS = (4, 8, 16, 32, 64)
BUDGETS = (1000, 100000)


def patterns(width):
    return {
        "clifford_baseline": (),
        "one_t": ((0, 1),),
        "eight_t_same_wire": ((0, 1),) * 8,
        "eight_t_distributed": tuple((i % width, 1) for i in range(8)),
        "cancel_t_tdg": tuple((i, sign) for i in range(width) for sign in (1, -1)),
        "one_t_per_wire": tuple((i, 1) for i in range(width)),
        "one_t_per_wire_plus_one": tuple((i, 1) for i in range(width)) + ((0, 1),),
    }


def main():
    assert sys.flags.isolated and qcontract.__version__ == "0.1.0a3"
    assert pathlib.Path(qcontract.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve())
    rows = []
    for width in WIDTHS:
        labels = ("X" * width, "Z" + "I" * (width - 2) + "Z")
        plan = Plan((zero_input("Global X phase coherence", stabilizes=pauli_on(width, tuple((w, "X") for w in range(width)))),
                     zero_input("Endpoint ZZ correlation", stabilizes=pauli_on(width, ((0, "Z"), (width - 1, "Z"))))))
        for name, phases in patterns(width).items():
            circuit = QuantumCircuit(width)
            circuit.h(0)
            for wire in range(1, width):
                circuit.cx(0, wire)
            for wire, sign in phases:
                (circuit.t if sign == 1 else circuit.tdg)(wire)
            residue = sum(sign for _, sign in phases) % 8
            expected = ("PASS" if residue == 0 else "FAIL", "PASS")
            # GHZ state = (|0...0> + exp(i*pi*residue/4)|1...1>)/sqrt(2).
            # Thus <X^n> = cos(pi*residue/4), <Z0 Zn-1> = 1.
            if width <= 8:
                state = Statevector.from_instruction(circuit)
                numeric = tuple("PASS" if np.isclose(state.expectation_value(Pauli(label)), 1,
                                                      rtol=0, atol=1e-12) else "FAIL"
                                for label in labels)
                assert numeric == expected, (width, name, numeric, expected)
            start = time.perf_counter_ns()
            prepared = prepare(circuit)
            prep_ns = time.perf_counter_ns() - start
            zero_quota = plan.verify(prepared, max_work=1)
            assert all(result.status == "INCONCLUSIVE" for _, result in zero_quota.results)
            previous = ("INCONCLUSIVE", "INCONCLUSIVE")
            for budget in BUDGETS:
                start = time.perf_counter_ns()
                report = plan.verify(prepared, max_work=budget)
                verify_ns = time.perf_counter_ns() - start
                observed = tuple(result.status for _, result in report.results)
                assert len(observed) == len(expected)
                for got, want, earlier in zip(observed, expected, previous):
                    assert got in (want, "INCONCLUSIVE", "UNSUPPORTED"), (width, name, budget, got, want)
                    # A larger work allowance must not contradict a smaller exact decision.
                    if earlier in ("PASS", "FAIL") and got in ("PASS", "FAIL"):
                        assert earlier == got
                if width == 4 and name in ("clifford_baseline", "one_t") and budget == BUDGETS[-1]:
                    assert observed == expected, (name, observed, expected)
                previous = observed
                rows.append({"width": width, "case": name, "t_count": len(phases),
                             "phase_mod_8": residue, "gates": len(circuit.data), "budget": budget,
                             "expected": expected, "observed": observed,
                             "prepare_ns_diagnostic": prep_ns, "verify_ns_diagnostic": verify_ns,
                             "report": report.explain()})
    counts = {status: sum(row["observed"].count(status) for row in rows)
              for status in ("PASS", "FAIL", "INCONCLUSIVE", "UNSUPPORTED")}
    assert len(rows) == 70 and sum(counts.values()) == 140
    print(json.dumps({"scope": "authored phase-GHZ controls, not general non-Clifford scaling",
                      "rows": rows, "status_counts": counts,
                      "correct_decisions": counts["PASS"] + counts["FAIL"],
                      "total_obligations": 140, "wrong_decisions": 0},
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

"""Compare existing preparation policies; no new verifier route or guarantee."""
import json
import pathlib
import random
import sys
import time

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector, Pauli
from _qcontract_native_api import Plan, prepare, zero_input
import _qcontract_native_api as qcontract

POLICIES = {
    "default": {},
    "plain": {"prepare_state": True, "state_backend": "plain"},
    "weighted": {"prepare_state": True, "state_backend": "phase-weighted"},
}
BUDGETS = (1000, 100000)
BUILD_WORK = 2000000
NODES = 65536


def cases():
    for n in (4, 8, 16, 32, 64):
        for name, count in (("no_t", 0), ("one_t_each", n), ("one_t_each_plus_one", n+1)):
            c = QuantumCircuit(n)
            c.h(0)
            for i in range(1, n):
                c.cx(0, i)
            for i in range(count):
                c.t(i % n)
            yield n, name, c, ("X"*n, "Z"+"I"*(n-2)+"Z"), ("PASS" if count % 8 == 0 else "FAIL", "PASS")
    # General small random Clifford+T controls, not only phase-GHZ.
    for seed in range(8):
        rng = random.Random(seed+801)
        n = 4
        c = QuantumCircuit(n)
        for _ in range(24):
            gate = rng.choice(("h", "s", "sdg", "x", "z", "t", "tdg", "cx"))
            if gate == "cx":
                getattr(c, gate)(*rng.sample(range(n), 2))
            else:
                getattr(c, gate)(rng.randrange(n))
        labels = ("XXXX", "ZIIZ", "IYXI", "IIII")
        v = Statevector.from_instruction(c)
        expected = tuple("PASS" if np.isclose(v.expectation_value(Pauli(label)), 1, rtol=0, atol=1e-12) else "FAIL" for label in labels)
        yield n, "random_"+str(seed), c, labels, expected


def main():
    assert sys.flags.isolated and qcontract.__version__ == "0.1.0a3"
    assert pathlib.Path(qcontract.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve())
    rows = []
    for n, name, circuit, labels, expected in cases():
        if n <= 8:
            v = Statevector.from_instruction(circuit)
            assert expected == tuple("PASS" if np.isclose(v.expectation_value(Pauli(label)), 1, rtol=0, atol=1e-12) else "FAIL" for label in labels)
        plan = Plan(tuple(zero_input(label, stabilizes=label) for label in labels))
        for policy, options in POLICIES.items():
            start = time.perf_counter_ns()
            p = prepare(circuit, state_build_work=BUILD_WORK, state_nodes=NODES, **options)
            build_ns = time.perf_counter_ns()-start
            assert all(r.status == "INCONCLUSIVE" for _, r in plan.verify(p, max_work=1).results)
            for budget in BUDGETS:
                start = time.perf_counter_ns()
                report = plan.verify(p, max_work=budget)
                verify_ns = time.perf_counter_ns()-start
                got = tuple(r.status for _, r in report.results)
                assert len(got) == len(expected)
                assert all(a in (b, "INCONCLUSIVE", "UNSUPPORTED") for a,b in zip(got,expected)), (n,name,policy,budget,got,expected)
                rows.append({"width": n, "case": name, "policy": policy, "query_budget": budget,
                             "configured_state_build_work": BUILD_WORK if policy != "default" else 0,
                             "state_nodes_cap": NODES, "build_ns_diagnostic": build_ns,
                             "verify_ns_diagnostic": verify_ns, "expected": expected,
                             "observed": got, "reports": report.explain()})
    assert len(rows) == 138
    print(json.dumps({"scope": "existing policy tradeoffs, preparation charged separately; not a speed claim",
                      "rows": rows}, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

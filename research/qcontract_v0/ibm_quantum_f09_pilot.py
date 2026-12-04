"""F09 pilot. Run from a trusted Python 3.12 environment with the exact core wheel.
Qiskit is an external experimental dependency; default is offline, never submit.
Physical execution requires explicit backend and --execute after checking quota.
"""
import argparse
import json
import os
import sys

from qcontract import Circuit, ContractIR, transition
from qcontract.sdk_workflow import bind, SDKPolicy
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector


def prepare(n):
    core = Circuit(n).h(0)
    qc = QuantumCircuit(n)
    qc.h(0)
    for i in range(1, n):
        core.cx(0, i)
        qc.cx(0, i)
    program = core.snapshot()
    claim = transition(f"ghz-{n}", before="I" * (n - 1) + "Z", after="X" * n)
    flow = bind(ContractIR(n, (claim,)), policy=SDKPolicy(portable=True))
    report = flow.verify(program)
    report.require(portable=True)
    if not flow.replay(program, report.evidence).established:
        raise RuntimeError("QContract replay failed; do not submit")
    return qc


def measured(qc, basis):
    circuit = qc.copy()
    if basis == "X":
        for i in range(qc.num_qubits):
            circuit.h(i)
    circuit.measure_all()
    return circuit


def ideal(qc, basis):
    state = qc.copy()
    if basis == "X":
        for i in range(qc.num_qubits):
            state.h(i)
    return Statevector.from_instruction(state).probabilities_dict()


def summarize(counts, expected, n, basis):
    total = sum(counts.values())
    if total <= 0:
        raise RuntimeError("Empty measurement result")
    observed = {k: v / total for k, v in counts.items()}
    tv = 0.5 * sum(abs(observed.get(k, 0) - expected.get(k, 0))
                   for k in observed.keys() | expected.keys())
    def parity(indices):
        return sum(p * (-1) ** sum(int(k[-1-i]) for i in indices)
                   for k, p in observed.items())
    stabilizers = ({"X" * n: parity(range(n))} if basis == "X"
                   else {f"Z0Z{i}": parity((0, i)) for i in range(1, n)})
    return {"shots": total, "counts": counts, "total_variation": tv,
            "stabilizers": stabilizers}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--backend")
    args = p.parse_args()
    if sys.version_info[:2] != (3, 12):
        p.error("Use the Alpha's supported Python 3.12")
    if args.execute and not args.backend:
        p.error("--execute requires explicit --backend and verified quota")
    circuits, references, records = [], [], []
    for n in (2, 3, 5):
        qc = prepare(n)
        for basis in ("Z", "X"):
            expected = ideal(qc, basis)
            if basis == "Z":
                assert abs(expected.get("0" * n, 0) - 0.5) < 1e-10
                assert abs(expected.get("1" * n, 0) - 0.5) < 1e-10
            else:
                assert sum(p for k, p in expected.items()
                           if k.count("1") % 2) < 1e-10
            references.append(expected)
            circuits.append(measured(qc, basis))
            records.append({"n": n, "basis": basis, "qcontract_replay": "PASS",
                            "ideal_distribution": expected})
    print(json.dumps({"mode": "offline_preflight", "records": records,
                      "physical_jobs": 0}), flush=True)
    if not args.execute:
        return
    from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2
    from qiskit.transpiler import generate_preset_pass_manager
    token = os.environ.get("IBM_QUANTUM_API_KEY")
    instance = os.environ.get("IBM_QUANTUM_CRN")
    if not token or not instance:
        p.error("IBM credentials missing; use protected environment variables")
    service = QiskitRuntimeService(channel="ibm_quantum_platform",
                                   token=token, instance=instance)
    backend = service.backend(args.backend)
    if not backend.status().operational or backend.configuration().simulator:
        p.error("Select an operational physical backend")
    pm = generate_preset_pass_manager(backend=backend, optimization_level=1,
                                      seed_transpiler=42)
    isa = pm.run(circuits)
    for record, circuit in zip(records, isa, strict=True):
        record["isa_depth"] = circuit.depth()
        record["isa_gate_counts"] = dict(circuit.count_ops())
        record["layout"] = str(circuit.layout)
    job = SamplerV2(mode=backend).run(isa, shots=1024)
    print(json.dumps({"physical_job_id": job.job_id(),
                      "backend": args.backend}), flush=True)
    result = job.result()
    for record, pub, expected in zip(records, result, references, strict=True):
        record.update(summarize(pub.data.meas.get_counts(), expected,
                                record["n"], record["basis"]))
    print(json.dumps({"mode": "physical", "job_id": job.job_id(),
                      "backend": args.backend, "records": records}))


if __name__ == "__main__":
    main()

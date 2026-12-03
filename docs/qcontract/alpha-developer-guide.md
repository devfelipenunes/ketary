# QContract — local Alpha developer guide

**Status:** internally qualified Alpha, not public release. Target #798, commit `dc401dc0e299549eed6ed2b2e90075d4ab070cea`. The current qualified fallback is O07 (`70bfe868cef392368d5ab53a4beceaf5a2cad9a4`). Only use a candidate after verifying its exact identity. Internal qualification is complete: 16/16 workflows and 25/25 scientific jobs passed on the exact head, merged into sdk/definitive-integration at 0d36c8edc65ec03c25b756144f967ebc02442823. The matched public-parser benchmark passed. External review and publication remain separate.

QContract is a Python Contract-First SDK for defining mathematical properties, implementing quantum circuits, verifying those properties, and executing only after required checks pass. Its exact verification is limited to admitted ideal mathematical profiles; it is not a general quantum algorithm proof system or hardware validation.

## 1. Install offline

Python 3.12 (Linux, Windows, macOS). Obtain the core wheel from the reviewed [Alpha CI run](https://github.com/devfelipenunes/ketary/actions/runs/46925953131). Core-only distribution, no mandatory Qiskit, NumPy or native engine. Do not install a similarly named package from an index.

Filename: `qcontract_p02_core_local-0.1.0a0-py3-none-any.whl`

SHA-256: `d1a439909285da53cc5906c558e45f711847b1eff04eba5b0cd548f5ab33c1ab`

Use a trusted independent copy of this hash. Confirm with `sha256sum` on Linux, `shasum -a 256` on macOS or `Get-FileHash -Algorithm SHA256` in PowerShell. Create a fresh environment:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --no-index --no-deps ./qcontract_p02_core_local-0.1.0a0-py3-none-any.whl
python -m pip check
qcontract describe
```

On Windows use `py -3.12 -m venv .venv` and `.venv\Scripts\Activate.ps1`, or the venv Python directly. Python 3.13 is not supported by package metadata.

## 2. Contract-first workflow

```python
from pathlib import Path
from qcontract import Circuit, ContractIR, ExecutionPolicy
from qcontract.sdk_workflow import bind

intent = ContractIR.states(2, XX="XX", ZZ="ZZ")
workflow = bind(intent)
program = Circuit(2).h(0).cx(0, 1).snapshot()
report = workflow.verify(program)
assert report.accepted and report.portable_complete
assert workflow.replay(program, report.evidence).established
Path("bell-evidence.json").write_bytes(report.evidence)
print([(row.name, row.verdict) for row in report.rows])

mutant = Circuit.from_program(program).z(0).snapshot()
assert not workflow.verify(mutant).accepted
assert not workflow.replay(mutant, report.evidence).established
print(workflow.explain(mutant))

verified, result, usage = workflow.run(
    program, execution_policy=ExecutionPolicy(backend="sparse")
)
assert verified.accepted
print("Verified execution:", usage)
```

Expected: XX and ZZ PASS on Bell; XX FAIL and ZZ PASS for the phase mutant. The original evidence cannot establish a different program. Execution is ideal numeric, with explicit policy, not proof of hardware behavior. Preserve the intent, program, references (if applicable), report bytes and trusted hashes. Do not pass report objects as authorization.

## 3. Supported scope

- Static Clifford: signed Pauli transition (all-input) and state-eigen (zero-input); up to 1024 wires and 64 claims under quotas.
- Structured Clifford+T transition: single contiguous diagonal T block, exact admitted profile only; general non-Clifford cases may be UNSUPPORTED.
- Residual equivalence: bounded admitted residuals, modulo global phase where applicable; strict global phase unsupported by that route.
- Sparse/dense execution: separate logical and support caps; not a promise of 1024-qubit statevector simulation.
- Optional native and interoperability profiles: separately qualified, not silently selected by the bound workflow. See [developer reference](v0-developer-reference.md) and [onboarding](v0-alpha-onboarding.md).

PASS establishes the specified mathematical obligation, FAIL refutes it, INCONCLUSIVE exhausts the available decision route/budget, UNSUPPORTED is outside the admitted profile. Only all required PASS with complete evidence when requested allows execution. A valid replay may contain FAIL. State-eigen completeness is not equivalent to arbitrary algorithm correctness.

## 4. Verification and benchmarks

Research corpus: 3072 distinct program/contract pairs; 2150/2150 defective detected by both QContract and matched Qiskit assertions; 224 all-input decisions. Ising: 8 ideal scenarios, four phase mutants missed by conservation-only contracts. O02 #790: up to 43.90x nonportable improvement against older QContract on matched workloads; Stim warm remains faster in measured cases. O08 #795: 37.08x prototype replay speedup on one large fixture, not actual public parser. Do not claim general superiority or an independent human audit.

Exact target #798: canonical core 227 passed + 1 skipped per platform (681 passed across three OS); Alpha run passed four jobs, including matrix evidence. Audit: seven ZIPs, six manifests, 27 wheels, 837 RECORD rows, five unique wheel hashes. Evidence records integrity, not publisher authentication. O10 full public-parser profile passed on the exact candidate (run 46925952985, 48 subprocesses). At 1024 wires, 30000 gates and 64 claims: 9688.04 → 295.40 ms without checkpoints (32.80x), 9991.92 → 444.03 ms with checkpoints (22.50x); equal median peak RSS in each matched pair and identical evidence SHA/verdicts. These are workload-specific results. The 25-task scientific regression passed (run 46925953092, 25/25 jobs). All 16 observed workflows succeeded on the exact candidate.

## 5. Pilot and contribution

Before a pilot, record Python/platform, exact candidate commit and wheel hash, original intent, elapsed time and reproducible minimal example. Report failures, unclear diagnostics and unsupported routes without changing original intent. Human developer study and independent mathematical/security review have not been performed. No public registry release approved.

See [evidence provenance](sdk-evidence-provenance.md), [independent review](sdk-independent-review-handoff.md), [closure gates](sdk-alpha-optimization-closure.md), and [research archive index](sdk-alpha-research-index.md).
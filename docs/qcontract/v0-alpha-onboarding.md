# Local Alpha onboarding (not public release)

This guide is for the qualified experimental profiles. Python 3.12 only. Obtain the exact wheel and SHA-256 from the [canonical current profile](current-profile.md) for Linux, Windows or macOS; verify the hash independently of the downloaded archive. Do not install a similarly named public package.

## Install the core and verify the CLI

Use a fresh Python 3.12 environment and the exact, hash-verified core wheel
from the reviewed artifact. No Qiskit, NumPy or Rust installation is
required for this profile. Run the commands from that environment:

```sh
python -m pip install --no-index --no-deps path/to/reviewed-core.whl
python -m pip check
qcontract describe
qcontract init bell
qcontract check bell/program.json bell/contract.json
qcontract verify bell/program.json bell/contract.json
qcontract explain bell/program.json bell/contract.json
qcontract run bell/program.json bell/contract.json --shots 32 --seed 7
```

The placeholder path must be replaced with the actual wheel filename.
The generated contract file is a frozen teaching requirement; review it
before changing the implementation. Exit 0 means success, 1 means required
verification did not establish all claims, and 2 means invalid input or
operation error. Retain the JSON output and the exact wheel hash. The CLI
is core-only, not the native API. Five minutes is a first-use design
target, not a measured human outcome.

## First contract

Install the reviewed preview wheel in a fresh venv by its exact path. Use the canonical Python entry point:

```python
from qcontract import Circuit, Observable, ContractIR, state_eigen, verify

intent = ContractIR(2, (state_eigen("X correlation", observable=Observable.from_label("XX")),))
program = Circuit(2).h(0).cx(0, 1).snapshot()
assert verify(program, intent)[0].status == "PASS"
mutant = Circuit(2).h(0).cx(0, 1).z(0).snapshot()
assert verify(mutant, intent)[0].status == "FAIL"
```

The requirement is independently chosen before the implementation. XX detects a phase error that measurement frequencies alone can miss. It is an ideal zero-input state condition, not an arbitrary all-input proof. Use the [preview guide](v0-preview.md) for bundle installation, CLI and checked execution. See the [developer reference](v0-developer-reference.md) and [installed examples](preview_examples/README.md) for pytest integration.

## Choosing a profile

| Profile | Admitted | Boundary |
|---|---|---|
| Independent wide Clifford | Transition and StateEigen, up to 1024 wires within quotas | No arbitrary rotations, dynamic circuits or general statevector scaling |
| Optional native | Ten typed families, up to 64 wires subject to narrower domain limits | Native report is not automatically an independently replayed certificate |
| Numeric reference execution | Bounded dense/sparse, separate work caps | Numeric execution does not establish exact verification |
| Optional dense-vector | Explicit NumPy installation, same bounded dense result and quotas | No automatic fallback or hard memory/time bound |
| Optional Qiskit/OpenQASM | Trusted static subset, eight gates | No sandbox, custom gates, arbitrary phase or dynamic control |

PASS means the stated ideal property was established within admitted semantics. FAIL refutes it; INCONCLUSIVE means no decision; UNSUPPORTED means outside the profile. A required check fails closed unless the chosen policy establishes it. The local Alpha identities are frozen separately; see [identity policy](v0-local-release-identity.md).

The direct source package is the local core build path. The repository root is not an installable distribution; the independent core and optional native profiles remain distinct until final qualification. Do not give a public pip install command before release approval.

## Numerical profile

For optional vectorized execution, install a reviewed NumPy wheel in the same environment (the core has no mandatory NumPy dependency). Choose `ExecutionPolicy(backend="dense-vector")` explicitly; use the original `dense` policy for aggregate variational budgets. See the [developer reference](v0-developer-reference.md#experimental-numerical-optimization) for bounded synthesis, explicit tolerance misses and interpretation of partial searches. No public QContract package installation is authorized.

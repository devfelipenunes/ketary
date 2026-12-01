# QContract — Quantum Contract-First

An experimental Python SDK for specifying mathematical intent, implementing
bounded quantum programs, and verifying their stated ideal properties.
The independent core owns ProgramIR; Qiskit is optional for interoperability.
The native exact verifier is a separate optional local distribution.
No custom language, general hardware guarantee, production certification,
or public package publication is claimed.

## Start with the local Alpha

Use Python 3.12 and a reviewed local wheel. From a verified checkout, build
the independent core directly from its canonical package:

```sh
python -m pip wheel --no-deps --wheel-dir dist ./packages/qcontract-core
```

Install the exact reviewed wheel by path in a fresh virtual environment.
The current experimental import remains `qcontract_v0_preview`, distinct
from the installed native Alpha `qcontract` namespace. The final public
name and release are not authorized.

```python
from qcontract_v0_preview import Circuit, Observable, ContractIR, state_eigen, verify

intent = ContractIR(2, (state_eigen("X correlation", observable=Observable.from_label("XX")),))
program = Circuit(2).h(0).cx(0, 1).snapshot()
assert verify(program, intent)[0].status == "PASS"
```

Read the [local onboarding](docs/qcontract/v0-alpha-onboarding.md),
[capability and installation guide](docs/qcontract/v0-preview.md),
[developer reference](docs/qcontract/v0-developer-reference.md),
and [closure register](docs/qcontract/v0-alpha-closure.md).
The core-only Clifford verifier admits Transition and StateEigen up to
1024 wires within its logical budget. Native exact verification covers
ten admitted contract families up to 64 wires with narrower domain caps.
This is not general 1024-wire simulation. Numerical execution is not proof.

## Repository organization

- `packages/qcontract-core/`: authoritative independent Python source.
- `research/qcontract_v0/`: regression and qualification scripts, not duplicate runtime.
- `packages/qcontract-native-api/`: authoritative native facade and mathematical Python sources.
- `packages/qcontract-native-engine/pyo3/`: authoritative Rust extension.
- `research/native_contract_engine/`: native research, compatibility shims and qualified local staging.
- `research/qcontract_lean/`: scoped formal experiments.
- `src/ketary/`: historical SDK, retained for compatibility and regression evidence.

The root project metadata still builds the legacy Ketary package. It is
intentionally not the QContract distribution. Do not use root `pip install .`
to install QContract.
## Development status

The default branch is the preserved local Alpha. Next-version work remains
isolated and is not part of the Alpha distribution.

- [Next-version architecture candidate](https://github.com/devfelipenunes/ketary/pull/652)
- [Scientific research and evidence](https://github.com/devfelipenunes/ketary/pull/653)
- [Integrated evidence performance candidate](https://github.com/devfelipenunes/ketary/pull/655)
- [Repository maintenance and archived work](docs/repository-maintenance.md)
- [Release validation](docs/release-validation.md) and [security policy](SECURITY.md)

Dedicated-host performance and independent review remain separate gates.
Do not treat research-only diagnostics as production or release approval.

## Historical Ketary SDK

The historical Qiskit-based SDK is retained for compatibility and regression.
See the [legacy SDK guide](docs/legacy-ketary.md) for its original examples,
installation instructions, and documentation links. It is not the current
QContract core.

Apache-2.0; see [LICENSE](LICENSE) and [third-party review](docs/third-party-review.md).

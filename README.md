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

---

## Historical Ketary SDK

**Quantum Software Engineering SDK**

Ketary is an experimental Python SDK for mathematical modeling, controlled
experimentation, analysis, verification and diagnosis of small quantum programs.
It uses Qiskit as the authoritative circuit and ideal-state execution model.
Expressiveness and performance are quality attributes; the goal is reliable,
reproducible quantum software engineering, not a replacement for Qiskit.

```python
import ketary as q

circuit = q.bell()
result = circuit.run()
XX = q.X(0) @ q.X(1)

result.test.expectation(XX, 1).require()
print(result.math.probabilities())
```

## QContract — quantum contract-first development

The historical experimental QContract layer described below keeps Qiskit as the source circuit model; the independent core above supersedes that product direction.
Design a mathematical guarantee and its admitted scope before writing gates,
then verify, challenge the contract with defects and allowed variations, and
retain evidence. Start with the [QContract guide](docs/qcontract/README.md)
and [contract design canvas](docs/qcontract/contract-design.md). It is a local
Alpha candidate; no claim of arbitrary program correctness or hardware guarantees.

## Build. Understand. Verify.

Build a circuit with fluent gates, analyze an independent snapshot using
mathematical expressions, and state which numerical properties must hold.
For example, a phase error can preserve measurement probabilities:

```python
expected = q.bell()
observed = expected.copy().z(0)
contract = expected.contract(expectations={q.X(0) @ q.X(1): 1})

contract.verify(expected.run()).require()
assert contract.verify(observed.run()).status == "FAIL"

report = observed.test.compare(expected)
if report.evidence is not None:
    report.evidence.reproduce()
```

The counterexample is specific to a failing input; the report does not prove
root cause. Matching samples alone do not prove operator equivalence.

## Get started

Python 3.12.x only. From a verified local checkout:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install .
python examples/first_verification.py
```

**Pre-alpha:** version 0.1.0.dev0, experimental API, no PyPI release.
No hardware execution, general compiler, or claim of formal verification.

## One API, progressive control

| Concept | Purpose |
|---|---|
| Circuit | Construct and compose a program |
| Result | Inspect a reusable ideal-state snapshot |
| Observable | Express real Pauli mathematics |
| Contract | Reuse explicit numerical expectations |

Advanced capabilities (symbolic sweeps, named selections/checkpoints, debugging,
replay, resources, optional dynamic Aer execution) are available when needed.
Native interoperability is explicit. Existing aliases continue to work.

- [Getting started](docs/getting-started.md)
- [Core API and design principles](docs/core-api.md)
- [Tutorial](docs/tutorial.md)
- [How-to guides](docs/how-to.md)
- [Language guide](docs/language-guide.md)
- [Mathematical guide](docs/mathematical-guide.md)
- [Verification guide](docs/verification-guide.md)
- [API reference](docs/reference.md)
- [Architecture and decision records](docs/architecture.md)
- [Architecture progression and scalability](docs/architecture-roadmap.md)
- [Complete surface map](docs/api-surface.md)
- [API decision policy](docs/api-decision-policy.md)
- [Circuit Challenge](docs/circuit-challenge.md)
- [Maturity review](docs/maturity-review.md)
- [Technical consolidation roadmap](docs/technical-consolidation.md)
- [Production qualification roadmap](docs/production-qualification.md)
- [Capability and qualification matrix](docs/capability-matrix.md)
- [Mathematical contract traceability](docs/mathematical-contract-matrix.md)
- [Known limitations](docs/known-limitations.md)
- [Compatibility policy](docs/compatibility.md)

## Development and validation

Use the pinned Python version and constraints from the repository.
See [release validation](docs/release-validation.md) for exact test,
benchmark and packaging commands, and [architecture](docs/architecture.md)
for boundaries. All changes go through CI-gated pull requests. No release or
dedicated-host performance claims are made.

Apache-2.0; see LICENSE and [third-party review](docs/third-party-review.md).

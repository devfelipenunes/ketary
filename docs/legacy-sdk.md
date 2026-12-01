# Historical SDK

**Quantum Software Engineering SDK**

The historical implementation is an experimental Python SDK for mathematical modeling, controlled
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
retain evidence. Start with the [QContract guide](qcontract/README.md)
and [contract design canvas](qcontract/contract-design.md). It is a local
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

- [Getting started](getting-started.md)
- [Core API and design principles](core-api.md)
- [Tutorial](tutorial.md)
- [How-to guides](how-to.md)
- [Language guide](language-guide.md)
- [Mathematical guide](mathematical-guide.md)
- [Verification guide](verification-guide.md)
- [API reference](reference.md)
- [Architecture and decision records](architecture.md)
- [Architecture progression and scalability](architecture-roadmap.md)
- [Complete surface map](api-surface.md)
- [API decision policy](api-decision-policy.md)
- [Circuit Challenge](circuit-challenge.md)
- [Maturity review](maturity-review.md)
- [Technical consolidation roadmap](technical-consolidation.md)
- [Production qualification roadmap](production-qualification.md)
- [Capability and qualification matrix](capability-matrix.md)
- [Mathematical contract traceability](mathematical-contract-matrix.md)
- [Known limitations](known-limitations.md)
- [Compatibility policy](compatibility.md)

## Development and validation

Use the pinned Python version and constraints from the repository.
See [release validation](release-validation.md) for exact test,
benchmark and packaging commands, and [architecture](architecture.md)
for boundaries. All changes go through CI-gated pull requests. No release or
dedicated-host performance claims are made.

Apache-2.0; see [LICENSE](../LICENSE) and [third-party review](third-party-review.md).

# QContract — Quantum Software Verification Infrastructure

**Specify. Build. Verify. Trust.**

QContract is experimental, contract-first verification infrastructure for quantum
software. It provides a Python SDK to specify mathematical properties, build or
admit quantum programs, verify bounded properties, and retain replayable evidence.

Write the mathematical property first. Build the quantum program second.
Verify the stated property before accepting the implementation.

The verifier is the central capability; the independent SDK is the primary authoring
interface, not a replacement for general-purpose quantum SDKs. Optional adapters
support bounded interoperability. Independent formal replay in Lean is a research
track, not a guarantee that the entire SDK is formally verified.

Verification is limited to admitted ideal semantics and explicit resource budgets.
It is not a general hardware or production correctness guarantee. PASS establishes
only the declared property in scope; FAIL, UNSUPPORTED and INCONCLUSIVE do not
constitute acceptance.

See the [product positioning and verification strategy](docs/qcontract/verification-first-positioning.md).

## Start here: local Alpha candidate

Use Python 3.12 and the [canonical audited Alpha wheel](docs/qcontract/current-profile.md). For development of the frozen rollback baseline only, build the independent core from this checkout with:

```sh
python -m pip wheel --no-deps --wheel-dir dist ./packages/qcontract-core
```

For the optimized local recommendation follow the deterministic build and hash verification instructions on the canonical profile page. Create a fresh virtual environment and install the exact reviewed wheel
by path with `python -m pip install --no-index --no-deps <wheel-path>`.
No Qiskit, NumPy or Rust is required for this first exercise.

```python
from qcontract import Circuit, Observable, ContractIR, state_eigen, verify

# Specify the required property before implementing it.
intent = ContractIR(2, (
    state_eigen("X correlation", observable=Observable.from_label("XX")),
))

program = Circuit(2).h(0).cx(0, 1).snapshot()
assert verify(program, intent)[0].status == "PASS"

# A phase error breaks the contract even though measurement frequencies agree.
mutant = Circuit(2).h(0).cx(0, 1).z(0).snapshot()
assert verify(mutant, intent)[0].status == "FAIL"
```

The example verifies an ideal zero-input property, not arbitrary-input
equivalence or physical hardware behavior.

- [Start here: canonical Alpha installation and profile matrix](docs/qcontract/current-profile.md)
- [Optional performance features](docs/qcontract/alpha-performance-first-use.md)
- [Developer guide and historical evidence](docs/qcontract/alpha-developer-guide.md)
- [Local release identity](docs/qcontract/v0-local-release-identity.md)
- [Five-minute first exercise](docs/qcontract/first-contract.md)
- [Installation and capabilities](docs/qcontract/v0-alpha-onboarding.md)
- [API reference](docs/qcontract/v0-developer-reference.md)
- [Mathematical method](docs/qcontract/method-v1.md)
- [Limits and evidence](docs/qcontract/v0-preview.md)

## One product, one recommended entry point

Start with the independent core. The optional native verifier is an advanced
profile for additional typed domains. Use the single canonical Python entry point `qcontract`; the optional
native implementation remains private.
The root is not an installable distribution. No public package name or
registry release is authorized.

The core admits Clifford Transition and StateEigen verification up to 1024
wires under logical quotas; native exact verification admits ten families
up to 64 wires subject to narrower limits. Numerical execution is not proof.

## Development

Canonical sources live under packages/. Research and qualification remain
separate. The qualified product candidate is integrated into main; this is not
a public release or independent review. Next-session remains explicit opt-in and
experimental, not a new supported public API.

See [product gates](docs/qcontract/product-consolidation.md),
[repository maintenance](docs/repository-maintenance.md) and
[release validation](docs/release-validation.md).

Apache-2.0; see [LICENSE](LICENSE) and [security policy](SECURITY.md).

# V0 preview developer reference

This is the local experimental preview, not a released compatibility
promise. Python 3.12 only in the tested OS matrix. See [install and
profile guide](v0-preview.md).

| API | Contract |
|---|---|
| Circuit(width) | mutable bounded builder; h/s/sdg/x/z/cx/t/tdg; snapshot returns immutable ProgramIR |
| ProgramIR.then / adjoint | same-width sequential composition, exact inverse gates, bounded gate count |
| Observable.from_label | rightmost character is wire 0, signed Hermitian Pauli, explicit width retained |
| ContractIR(width, claims) | immutable named 1–64 claims; plan digest binds names/order and data |
| transition / state_eigen | all-input U†BU=A versus zero-input state +1 eigencondition |
| verify | four outcomes, explicit wide/native/auto selection; default wide Clifford; no Qiskit needed |
| resources / ResourceLimits | logical width, gates, depth and gate counts, not physical resources |
| compile_checked / run_checked | static Clifford only; reject unestablished claims and changed identities |
| portable_report.make_report / check_report | scoped independent evidence replay; partial if unavailable or exhausted |

The native verifier is optional and supports ten typed families up to
64 wires with narrower domain-specific limits. It is not a general
1024-wire exact verifier. The wide Clifford path supports Transition
and StateEigen only. Numeric backend admission does not certify
arbitrary circuits. There is no public stable namespace yet.

## Concise authoring (DX candidate)

Use the existing signed Pauli labels directly in the existing helpers:

```python
intent = ContractIR(2, (state_eigen("XX", observable="XX"),
                        transition("CNOT X", before="XX", after="IX")))
```

Labels retain explicit width and rightmost-wire-zero order; normalization
produces identical typed Claim and ContractIR data and digests. The explicit
Observable form still works. This is not a new language or contract family.

`Circuit.from_program(program)` creates an independent mutable builder.
`extend(program)` is identity-order composition only when widths match;
explicit mapping remains required for different widths. No proof is implied
by composition; verification is still required.

## Migration

Freeze a contract independently of its implementation. Export/import
only static admitted gates with the optional adapter. Start with a
small circuit and compare its ProgramIR and intended signed observable.
A changed global phase is not silently dropped. Measurements, reset,
arbitrary parameters and unknown custom gates are rejected. The
OpenQASM subset is not a sandbox; use trusted inputs.

## Project CI

Copy the small helper from
[contract_ci.py](preview_examples/contract_ci.py) into a project and
call it from pytest. The helper saves the canonical report before
checking acceptance, and rejects FAIL, INCONCLUSIVE, UNSUPPORTED and
missing independent evidence. Keep intent under review and version
control, not generated from the same implementation.

```python
def test_required_behavior(tmp_path):
    verify_required(program, frozen_intent, tmp_path / "report.json")
```

A downstream workflow should install the exact reviewed local wheel
from its artifact, then pytest, run the tests and retain reports even
on failures. The following template assumes an already downloaded
and independently hash-verified local wheel in wheelhouse/:

```yaml
steps:
  - run: python -m pip install --no-deps wheelhouse/qcontract_p02_core_local-0.1.0a0-py3-none-any.whl
  - run: python -m pip install pytest==8.3.5
  - run: python -I -m pytest --import-mode=importlib -q
  - uses: actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02
    if: always()
    with:
      name: contract-evidence
      path: reports/
```

For the workflow above, use an explicit reports/ directory in the
test instead of tmp_path if artifacts must survive the test process.
No public PyPI dependency or upload is assumed.

## Troubleshooting

Checked compilation and execution fail closed with `ValueError` when a required
property is not established. The message identifies the stage (source, target
or execution verification), the name and status of each unestablished claim,
the selected route and the allocated logical quota. A refutation is distinct
from an exhausted budget or an unsupported domain. These are diagnostics,
not a new proof, automatic engine switch or root-cause guarantee. Use `verify`
when structured per-claim results are needed.

- UNSUPPORTED: choose an admitted engine and supported domain, never
  treat this as a refutation. Install reviewed native wheels explicitly
  if using the native route.
- INCONCLUSIVE: record quota and scope, increase within admitted limits
  only if justified. No evidence means no independently certified PASS.
- FAIL: inspect the signed property and wire ordering, then the
  implementation; a refutation is not necessarily a root-cause diagnosis.
- Invalid reference: bind the exact reference program by its digest.
- Resource limit: reduce numerical execution support/width or choose a
  supported backend; do not convert a numeric approximation to a proof.

## Resource and trust boundary

Core verification quotas count admitted logical work, and numerical execution
uses separate support/work budgets. The independent core's fixed isolated
worker can impose a wall timeout and an optional Linux address-space limit;
it does not cover arbitrary native execution or all API calls. Native Linux
qualification has exercised fixed workloads under process limits; no general
hard RSS or sandbox guarantee follows. See the [security policy](../../SECURITY.md).
Use trusted programs, contracts, references and adapters only. Do not expose
this local Alpha as a multi-tenant execution service.

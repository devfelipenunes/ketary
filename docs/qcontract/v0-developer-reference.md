# V0 preview developer reference

This is the local experimental preview, not a released compatibility
promise. Python 3.12 only in the tested OS matrix. See [install and
profile guide](v0-preview.md). See the [installed root and member signatures](quality-api-signatures.md) for exact Python 3.12 defaults.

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

## Contract-first lifecycle and explicit sessions

Start with the requirement, then implement a circuit. These helpers preserve
the existing ContractIR names, order, widths and canonical representation.

```python
from qcontract import Circuit, ContractIR, compile_checked, run_checked
from qcontract.next_session import VerificationSession

intent = ContractIR.states(2, XX="XX", ZZ="ZZ")
program = Circuit(2).h(0).cx(0, 1).snapshot()
session = VerificationSession()
report = session.evaluate(program, intent, engine="wide-clifford", evidence=True)
report.require(evidence=True)
artifact = compile_checked(program, intent)
result = run_checked(artifact, intent)
```

The checked compile/run lifecycle is core Clifford only; it independently
checks obligations and rewrite evidence. It does not accept a SessionReport
as an authority token. Numerical execution is not mathematical proof.
Sessions remain experimental, single-threaded and local to a trusted
process. The default session routing is per claim; explicit native
requires allow_native=True and the optional installed native profile.
No silent fallback. Native verdicts do not supply complete portable
Clifford evidence. SessionReport.require(evidence=True) refuses partial
or unavailable evidence even when claims passed.

### Bound intent (experimental core-Clifford workflow)

Bind the immutable contract once and keep verification, compilation and
execution distinct. No repeated contract argument or hidden native fallback.

```python
from qcontract import Circuit, ContractIR
from qcontract.next_session import VerificationSession

intent = ContractIR.states(2, XX="XX", ZZ="ZZ")
flow = VerificationSession().bind(intent)
program = Circuit(2).h(0).cx(0, 1).snapshot()
report = flow.verify(program)
report.require(evidence=True)
artifact = flow.compile(program)
counts = flow.run(artifact).sample(128, seed=7)
```

The bound workflow is core-Clifford only; use the explicit session API
for native verification. The default requires complete independently
replayed portable evidence on source and target. If a property passes
but portable evidence is unavailable, compilation and execution stop.
`evidence=False` explicitly requests verdict-only acceptance; it does
not waive the checked compiler's rewrite replay or verification.
Compilation and execution recheck actual inputs rather than accepting
a report as an authorization token. The bound logical quota applies to
each verification call, not the sum of lifecycle work. Evidence replay,
rewrite checking and numerical execution have separate existing bounds;
pass an ExecutionPolicy to select and bound the numerical backend.
This is an experimental convenience, not a sandbox or hardware runner.

### Repair with mathematical feedback

Keep the original intent immutable. Inspect a failed implementation with
`flow.explain(program)`. The returned typed rows show the signed observable,
required input observable (transition only), computed conjugated image
when independently replayed, route, quota and evidence status. An absent
image is not a guessed value. For state conditions, the image must stabilize
the zero input with eigenvalue +1; it is not the final circuit state.
Labels here include an explicit sign and use rightmost wire zero.

```python
from qcontract import Circuit, ContractIR
from qcontract.next_session import VerificationSession
intent = ContractIR.states(2, XX="XX", ZZ="ZZ")
flow = VerificationSession().bind(intent)
faulty = Circuit(2).h(0).cx(0, 1).z(0).snapshot()
feedback = flow.explain(faulty)
assert feedback[0].status == "FAIL"
assert feedback[0].computed_image == "-IZ"
# In this example we know a Z was added by mistake. Undo it.
fixed = Circuit.from_program(faulty).z(0).snapshot()
artifact = flow.compile(fixed)
result = flow.run(artifact)
```

`explain` explicitly requests portable evidence for diagnosis, even if
the bound workflow uses verdict-only acceptance. It does not modify the
contract, identify a faulty gate, suggest a universal repair, or certify
non-Clifford/native domains. Repair decisions remain with the developer.

For a bounded Clifford transition, use the existing certificate producer
and independent replay via the session:

```python
from qcontract import Circuit, ContractIR, transition
from qcontract.next_session import VerificationSession

session = VerificationSession()
h = Circuit(1).h(0).snapshot()
first = session.certify_transition(h, transition("first", before="Z", after="X"))
second = session.certify_transition(h, transition("second", before="X", after="Z"))
result = session.compose((first, second))
assert result.status == "valid"
intent = ContractIR(1, (result.claim,))
session.evaluate(result.program, intent, evidence=True).require(evidence=True)
```

Composition requires matching signed intermediate observables. Every leaf
binds exact program and claim identities; cached replay remains charged
against the full logical budget. A non-valid composition status must not
be treated as acceptance. The convenience does not certify arbitrary
state conditions, native domains, or unavailable traces.

## Experimental numerical optimization

Numerical optimization is separate from exact contract verification. The
default synthesis and execution behavior is unchanged. For an explicit
bounded search, use:

```python
import math
from qcontract import Observable
from qcontract.execution_policy import ExecutionPolicy
from qcontract.variational import RotationLibrary, Rotation, ParameterizedCircuit, optimize_variational

library = RotationLibrary(max_depth=24, max_states=32768)
template = ParameterizedCircuit(1, 1, (Rotation("y", 0, 0),))
result = optimize_variational(
    template, library, (0., math.pi / 2, math.pi),
    lambda state: state.expectation(Observable.from_label("Z")),
    policy=ExecutionPolicy(backend="dense"),
    synthesis="bounded_shortest", tolerance=.025, max_evaluations=3,
)
assert result.search.complete
program = result.bound.program
```

The bounded strategy searches at most 128 fixed prefixes and indexed
suffixes, with a 48-gate cap; a miss raises when the caller requires an
approximation. This is not globally shortest synthesis or certified
approximation. Verify the resulting program against its independently
chosen contract using an admitted verification domain before accepting it.

Explicit `ExecutionPolicy(backend="dense-vector")` requires NumPy to be
installed separately. The original dense and sparse routes need no NumPy;
no automatic backend selection or fallback is introduced. The vector route
has the same logical width, work and state-slot limits as dense, and returns
the same result type. Logical bounds do not quantify physical memory.

The aggregate optimizer `optimize_variational_budgeted` currently requires
the original dense policy; its logical work excludes synthesis and scoring.
Check `stop_reason` and `result.search.complete` before interpreting a
partial incumbent. Neither numerical optimization nor a low energy is an
exact verification certificate.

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

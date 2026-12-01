# QContract in five minutes

Five minutes is a design target, not a measured human outcome. This example
requires Python 3.12 and a reviewed local core wheel. No cloud account,
Qiskit, Rust toolchain or hardware access is necessary for this exercise.

## 1. Install one wheel

In a new virtual environment, install the exact, hash-verified core wheel
provided with the reviewed qualification artifact. Replace the placeholder
with its actual filename. The source build, if needed, is
`python -m pip wheel --no-deps --wheel-dir dist ./packages/qcontract-core`.

```sh
python -m pip install --no-deps --no-index path/to/reviewed-core.whl
python -m pip check
```

## 2. Specify the intended property first

A Bell state should have positive XX and ZZ correlations. These are
zero-input state properties, not a proof for every possible input.

```python
from qcontract_v0_preview import Circuit, Observable, ContractIR, state_eigen
from qcontract_v0_preview.portable_report import make_report, check_report

intent = ContractIR(2, (
    state_eigen("X correlation", observable=Observable.from_label("XX")),
    state_eigen("Z correlation", observable=Observable.from_label("ZZ")),
))

program = Circuit(2).h(0).cx(0, 1).snapshot()
raw = make_report(program, intent)
checked = check_report(program, intent, raw)
assert checked.status == "valid"
assert [row.verdict for row in checked.rows] == ["PASS", "PASS"]

# Same computational-basis probabilities, wrong relative phase.
mutant = Circuit(2).h(0).cx(0, 1).z(0).snapshot()
bad_raw = make_report(mutant, intent)
bad = check_report(mutant, intent, bad_raw)
assert bad.status == "valid"
assert [row.verdict for row in bad.rows] == ["FAIL", "PASS"]
assert check_report(program, intent, raw + b" ").status == "invalid"
print("Original: PASS/PASS; phase mutant: FAIL/PASS")
```

## 3. Interpret the evidence

A valid report means the admitted evidence checked correctly, not that all
claims passed. Required claims must each be PASS. INCONCLUSIVE and
UNSUPPORTED are not success. Preserve report bytes, program, contract and
wheel hash together. A relative-phase fault can evade a test based only
on computational-basis measurement probabilities.

Next: [project CI](v0-developer-reference.md#project-ci),
[limits and installation](v0-preview.md), [methodology](method-v1.md).
The optional native profile is not required for first use. Public
distribution and final namespace are not approved. No hardware guarantee.

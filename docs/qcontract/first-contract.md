# Your first QContract contract

Goal: in approximately five minutes **after installing a reviewed wheel**,
understand why a mathematical contract catches a defect that a measurement
histogram can miss. Five minutes is a design target, not a measured human result.

## 1. Specify the requirement

We need the ideal two-qubit output state to have XX expectation +1.
This requirement is chosen before constructing the circuit.

```python
from qcontract_v0_preview import Circuit, Observable, ContractIR, state_eigen, verify

intent = ContractIR(2, (
    state_eigen("X correlation", observable=Observable.from_label("XX")),
))
```

## 2. Implement and verify

```python
program = Circuit(2).h(0).cx(0, 1).snapshot()
result = verify(program, intent)[0]
assert result.status == "PASS"
```

## 3. Introduce a phase defect without changing the requirement

```python
mutant = Circuit(2).h(0).cx(0, 1).z(0).snapshot()
assert verify(mutant, intent)[0].status == "FAIL"
```

The two states have the same computational-basis probabilities (00 and 11
with equal probability), but their relative phases differ. XX detects this.
The contract is a zero-input state condition, not a full characterization.

## 4. Handle limits explicitly

```python
assert verify(program, intent, max_work=1)[0].status == "INCONCLUSIVE"
```

PASS establishes the stated property in scope; FAIL refutes it;
INCONCLUSIVE is unresolved; UNSUPPORTED is outside the admitted profile.
A required check must not accept the latter two.

Continue with [installation](v0-alpha-onboarding.md) and the
[developer reference](v0-developer-reference.md). No cloud credentials,
hardware or optional dependency is required for this exercise.

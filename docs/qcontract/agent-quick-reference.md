# Agent and developer quick reference — experimental Alpha

## Supported gate authoring

The installed module is `qcontract`. Do not invent QuantumCircuit, Ry, transpile, or Qiskit imports for QContract. A Circuit is a mutable builder; snapshot returns ProgramIR. Gates: h, s, sdg, x, z, t, tdg, cx. Width and little-endian labels must match exactly.

```python
from qcontract import Circuit, ContractIR
from qcontract.next_session import VerificationSession

intent = ContractIR.states(2, XX="XX", ZZ="ZZ")
flow = VerificationSession().bind(intent)
program = Circuit(2).h(0).cx(0, 1).snapshot()
report = flow.verify(program)
report.require(evidence=True)
result = flow.run(flow.compile(program))
```

## Repair, not specification weakening

For this distinct example, a Z gate changes the sign of the XX correlation. Inspect replayed diagnostic data and change the implementation, retaining the original intent. Do not interpret a FAIL as a resource limit or edit the contract to obtain PASS.

```python
faulty = Circuit.from_program(program).z(0).snapshot()
for row in flow.explain(faulty):
    print(row.name, row.status, row.computed_image)
fixed = Circuit.from_program(faulty).z(0).snapshot()
assert flow.verify(fixed).accepted
```

## Numerical experiments

```python
from qcontract.execution_policy import ExecutionPolicy, execute
from qcontract import Observable

p = Circuit(2).h(0).t(0).cx(0, 1).snapshot()
state, usage = execute(p, ExecutionPolicy(max_support=4, max_work=1000))
print(state.expectation(Observable.from_label("ZZ")))
```

This numeric result is not an independently replayable proof. For non-Clifford native claims use explicit opt-in, explicit engine and admitted domains, check report status, and do not claim complete portable evidence. The checked compiler remains Clifford-only.

## Model evaluation evidence

Both tested small models failed all original six tasks per model. A syntax example and larger cap made 6/6 Qwen QContract generations and 4/6 Qwen Qiskit generations admissible; none solved the mathematical targets. SmolLM2 remained 0/6 admissible in each arm. Example guidance and token budget changed together; no isolated causal conclusion. Report parser rejection, API failure, resource exhaustion and mathematical error separately. Small model tests do not represent general agent capability. Run independent held-out trials before claiming productivity.

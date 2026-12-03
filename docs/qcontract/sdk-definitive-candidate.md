# QContract SDK candidate — Python first

This opt-in interface is not the public stable API. Existing Alpha exports and default routes remain intact.

```python
from qcontract import Circuit, ContractIR, ExecutionPolicy
from qcontract.sdk_session import SDKSession
intent = ContractIR.states(2, correlation="XX", parity="ZZ")
program = Circuit(2).h(0).cx(0, 1).snapshot()
session = SDKSession()
report = session.verify(program, intent, portable=True).require(portable=True)
report, result, usage = session.execute_verified(
    program, intent, execution_policy=ExecutionPolicy(backend="dense"))
assert report.program_digest == result.program_digest
```

## Route and evidence policy
- Wide Clifford: existing exact image route; opt-in complete compact report supports Transition/StateEigen with independent full replay. Checkpoints optional, not a speedup or succinct proof.
- Structured T: one contiguous diagonal block, Transition only. Independently recompute; opt-in specialized report supports portable replay.
- Residual equivalence: explicit reference identity, diagonal/Clifford residuals, equivalence up to phase only. Mixed residuals and strict phase remain unresolved. Specialized report requires the original reference programs to replay.
- No automatic native fallback, no hidden approximate verification. Existing native API remains separate.
- Equal per-claim quotas. Producer/replay each get a separate budget, not a total CPU or wall-time limit. Numerical execution has a distinct policy.
- No cached or external report serves as an authorization token. Execution reverifies actual immutable inputs.

## Release gate
Install exact wheels in clean Linux/Windows/macOS environments, module closure and RECORD/hash checks, regression and negative controls, external pilot, independent review. No PyPI publication or version promotion in R01.

## R02 mixed contracts
The `portable=True` policy selects the specialized report for mixed or non-Clifford plans. It independently rechecks every route, verdict and logical work charge. The reference mapping must contain exactly the referenced program digests, with at most 100,000 distinct reference operations and 200,000 combined operations. Repeated references are admitted once. These are structural caps, not CPU or RSS limits. Checkpoints are only supported for all-Clifford simple claims. A partial report never establishes full portable evidence. No external report is accepted as execution authorization.

## R03 bound workflow

```python
from qcontract import Circuit, ContractIR, ExecutionPolicy
from qcontract.sdk_workflow import bind, SDKPolicy

intent = ContractIR.states(2, correlation="XX", parity="ZZ")
workflow = bind(intent, policy=SDKPolicy())
program = Circuit(2).h(0).cx(0, 1).snapshot()
report, result, usage = workflow.run(program, execution_policy=ExecutionPolicy(backend="dense"))
assert workflow.replay(program, report.evidence).established
print(workflow.explain(program))
```

The bound object holds immutable intent, a typed policy and canonical reference entries. Replay checks supplied bytes independently, and never authorizes a later run. Run always re-verifies the actual program and separately enforces numerical resource limits. The replay input must include original program, intent and referenced programs. See sdk-pilot-handoff.md for the two-process automated rehearsal, not a completed external study.

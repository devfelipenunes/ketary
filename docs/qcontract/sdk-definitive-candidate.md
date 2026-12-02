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
- Structured T: one contiguous diagonal block, Transition only. Independently recompute, but no portable envelope yet.
- Residual equivalence: explicit reference identity, diagonal/Clifford residuals, equivalence up to phase only. Mixed residuals and strict phase remain unresolved.
- No automatic native fallback, no hidden approximate verification. Existing native API remains separate.
- Equal per-claim quotas. Producer/replay each get a separate budget, not a total CPU or wall-time limit. Numerical execution has a distinct policy.
- No cached or external report serves as an authorization token. Execution reverifies actual immutable inputs.

## Release gate
Install exact wheels in clean Linux/Windows/macOS environments, module closure and RECORD/hash checks, regression and negative controls, external pilot, independent review. No PyPI publication or version promotion in R01.

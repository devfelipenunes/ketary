# QContract core Alpha — first use and performance options

Use Python 3.12. This is an internal review candidate, not a published
release. The independent core distribution is
qcontract-p02-core-local 0.1.0a0, imported as qcontract. Native and Lean
profiles are separate and not required. Use the [canonical current profile](current-profile.md) to select the trusted exact wheel. The original qualification is
[qualification 47209906746](https://github.com/devfelipenunes/ketary/actions/runs/47209906746)
(source 006e87629329bcc8b3608a7445e5ffb230ca1e9e). Verify SHA-256
1295b9465324816e3130cc95ec43dbbc24b893eccad6a34cb8fbdfa157f15dcb.
Do not substitute an older native wheel or download an unverified package.

Linux/macOS (from the extracted wheel directory):

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --no-index --no-deps qcontract_p02_core_local-0.1.0a0-py3-none-any.whl
.venv/bin/python -m pip check
.venv/bin/qcontract --help
```

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install --no-index --no-deps qcontract_p02_core_local-0.1.0a0-py3-none-any.whl
.venv\Scripts\python.exe -m pip check
.venv\Scripts\qcontract.exe --help
```

Save as first_contract.py. No Qiskit, NumPy, Rust or Lean needed.

```python
from qcontract import Circuit, ContractIR, transition
from qcontract.sdk_workflow import bind, SDKPolicy
from qcontract.experimental_binary import produce_binary, replay_binary
from qcontract.experimental_replay_pool import ReplayPool, ReplayRequest

def main():
    claim = transition("bell", before="IZ", after="XX")
    program = Circuit(2).h(0).cx(0, 1).snapshot()
    flow = bind(ContractIR(2, (claim,)), policy=SDKPolicy(portable=True))
    report = flow.verify(program)
    report.require(portable=True)
    assert flow.replay(program, report.evidence).established

    # Optional experimental evidence, not interchangeable with JSON.
    binary = produce_binary(program, claim)
    assert binary is not None
    checked = replay_binary(program, claim, binary)
    assert checked.status == "valid" and checked.verdict == "PASS"

    request = ReplayRequest(program, claim, binary, encoding="binary")
    with ReplayPool(mode="process", max_workers=2) as pool:
        result = pool.verify_many((request,))
        assert result.results[0] == checked

if __name__ == "__main__":
    main()
```

Run with the venv interpreter. The main guard is required for spawn.
For single requests, prefer serial; the process example demonstrates the
optional interface, not a speed recommendation. A warm reusable pool is
useful only for suitable large batches. Auto remains serial until explicit
prepare() observes at least two workers and the batch passes the heuristic.
See [opt-in limits and lifecycle](alpha-opt-in-performance.md).

## Trust boundaries

- A valid replay with verdict FAIL is a verified refutation, not success
  of the mathematical requirement. Invalid, exhausted and unavailable
  never authorize execution.
- Binary version 1 is experimental, not a stable public interchange format.
  Identity hashing binds program/claim bytes, not publisher authenticity.
  Only admitted exact Clifford Transition; no general quantum proof.
- Pool requests must be trusted local typed objects. Never unpickle
  externally supplied requests or offer this pool as a hostile-input sandbox.
  Pending, aggregate and logical bounds are not OS-level resource quotas.
  Cancellation stops admission and drains active tasks, not a hard deadline.
- Use the established checked execution API for execution authorization.
  Neither a Replay nor a BatchReplay is an authority token.
- The separate native Lean tool is an optional external checker; not
  included in this wheel. See the internal evidence ledger.

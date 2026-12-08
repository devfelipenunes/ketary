# QContract core Alpha — first use and performance options

Use Python 3.12. This is an internally qualified local Alpha, not a published release. Use the [canonical current profile](current-profile.md) for the exact optimized wheel and its hash. Native and Lean profiles remain separate. The original baseline remains available for rollback.

To reproduce the optimized wheel locally from the pinned reviewed checkout, use a dedicated build environment with Python 3.12 and setuptools==80.9.0, wheel==0.45.1, packaging==25.0. Run:

```sh
python research/qcontract_v0/quality_build_local.py dist
````

This uses the reviewed deterministic staging process, without changing the frozen source tree. It rejects unexpected output bytes and never publishes. Install only the resulting wheel with SHA-256 0804fe690587a3bbd13c506bc251202a8ce4677ca2f90e6ed7e81df8f6f05a26. Use a separate runtime venv (the build tools are not runtime dependencies).

Linux/macOS (from the extracted wheel directory):

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --no-index --no-deps qcontract_p02_core_local-0.1.0a0+quality.unified.1-py3-none-any.whl
.venv/bin/python -m pip check
.venv/bin/qcontract --help
```

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install --no-index --no-deps qcontract_p02_core_local-0.1.0a0+quality.unified.1-py3-none-any.whl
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

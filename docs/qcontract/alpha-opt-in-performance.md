# Alpha opt-in integration (A02–A04, A06–A08)

Base: consolidated #816, exact qualified #814 head
66b22bc9cd41f692e3b4f7aa8605d0d7267e736a. New modules are explicit
experimental imports; root exports and default JSON dispatch unchanged.
No new dependency, wider gate/width/trace bounds, release or merge.

```python
from qcontract.experimental_binary import produce_binary, replay_binary
from qcontract.experimental_replay_pool import ReplayPool, ReplayRequest

# program and claim are existing typed Clifford Transition inputs.
raw = produce_binary(program, claim)
assert raw is not None
checked = replay_binary(program, claim, raw)

# Spawn-based process use must be guarded in script entry points.
if __name__ == "__main__":
    request = ReplayRequest(program, claim, raw, encoding="binary")
    with ReplayPool(mode="auto", max_workers=4) as pool:
        pool.prepare()  # optional: pay spawn cost before a later large batch
        batch = pool.verify_many((request,))
```

Binary metadata exactly matches #815 QCBD version 1; format is experimental,
not stable or interchangeable with the existing JSON schema. Replay validates
identity and every gate independently. An exhausted or unavailable result
is not a valid result. No implicit conversion or fallback.

Pool accepts trusted local typed requests only. Aggregate limits: 1000
requests, 32 MB evidence, 2M gate visits, eight workers, at most twice
workers pending futures. Results ordered; auto is explicitly requested,
serial until explicit prepare() observes >=2 workers, then process only for at
least 32 plausible requests with >=32000 gate visits. Plausible means at least
128 evidence bytes and a budget covering the gate count; this is routing only,
not verification. Explicit process mode remains available without prepare().
Warm-up is measured separately and may observe fewer than all workers.
Threshold is provisional and not a guarantee of speedup. On cancellation
of a process batch or worker failure, cancel queued tasks, drain active
bounded tasks, poison the context and return no partial batch. Cannot
forcibly interrupt running tasks; no deadline guarantee or hostile sandbox.
Default serial; no global worker pool. No public stable APIs or Lean binary.

Tests compare with #815 research reference and legacy replay, malformed
bytes, budget, mixed encoding, actual spawn, owner/lifecycle, process crash
pre-admission cancellation and deterministic cancellation after submission. Existing Alpha matrix stays intact.
Dedicated-host performance replication and active cancellation policy
remain explicit gates before any default policy or public stable format.

## A04/A07 follow-up
#817 exact ec06ffb34c223592fabc7a53981ce8abf7ff080b, 13 workflows and
four Alpha jobs green; 1043 controls per OS, 14 binary cells per OS all
improved, pure wheel 8ba69c71cbe5ec8275d24f8f6d1768d2b74da94cd642d75724e2195ac226352e.
Local Python 3.13 holdout seed 8192026: 32 short-invalid requests warmed
serial 1.781 ms vs auto 44.570 ms; cold auto 942.969 ms. Valid mixed 32
warmed serial 156.135 ms vs auto 78.481 ms, cold auto 774.745 ms.
Do not dispatch automatically into a cold pool. New opt-in prepare and
cheap-input heuristic preserve verifier semantics. Local six-control smoke
passed with four observed workers. New CI seed 8192027 independently tests
boundaries, exhausted/invalid cases and cancellation after submission.
A07 Linux interleaved isolated-wheel benchmark executes in shared CI;
dedicated host remains unavailable. No default behavior or public stable
schema change; no merge/release.
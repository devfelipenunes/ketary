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
        batch = pool.verify_many((request,))
```

Binary metadata exactly matches #815 QCBD version 1; format is experimental,
not stable or interchangeable with the existing JSON schema. Replay validates
identity and every gate independently. An exhausted or unavailable result
is not a valid result. No implicit conversion or fallback.

Pool accepts trusted local typed requests only. Aggregate limits: 1000
requests, 32 MB evidence, 2M gate visits, eight workers, at most twice
workers pending futures. Results ordered; auto is explicitly requested,
serial below 32 requests/32000 visits, otherwise process when >=2 workers.
Threshold is provisional and not a guarantee of speedup. On cancellation
of a process batch or worker failure, cancel queued tasks, drain active
bounded tasks, poison the context and return no partial batch. Cannot
forcibly interrupt running tasks; no deadline guarantee or hostile sandbox.
Default serial; no global worker pool. No public stable APIs or Lean binary.

Tests compare with #815 research reference and legacy replay, malformed
bytes, budget, mixed encoding, actual spawn, owner/lifecycle, process crash
and pre-admission cancellation. Existing Alpha matrix stays intact.
Dedicated-host performance replication and active cancellation policy
remain explicit gates before any default policy or public stable format.

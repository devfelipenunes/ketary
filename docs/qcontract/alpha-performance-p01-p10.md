# Alpha performance P01–P10

Frozen reference: 73b6d2f38a6e743619a7c79f41ef3c7d13b97988. This PR is an
Alpha candidate, not a release or a change to the frozen published evidence.
No Lean research code, schema change, native dependency or API expansion.

| Front | First qualification | Remaining gate |
| --- | --- | --- |
| P01 | Installed replay latency samples versus exact reference | Dedicated host, wider repeat distributions |
| P02 | 8–1024 wires, up to 4096 gates, batch 1/10/64 | Larger aggregate claim counts through bounded chunks; above profile separate |
| P03 | Python tracemalloc peak by stage | Fresh-process RSS and allocation analysis |
| P04 | Experimental binary trace payload roundtrip and size | Independent bound/identity/schema qualification; not runtime format |
| P05 | Lazy generator selection, original independent multiplication | Further algorithm changes only after parity |
| P06 | 32 requests, threads/processes 1/2/4/8/16 including startup | Persistent workers, throughput under varied loads |
| P07 | Cache six immutable local generator-derived tables | Cache policy and concurrency diagnostics; no program/claim cache |
| P08 | Reference research PR #807 native Linux executable | Compiler flags, ABI and portable package qualification separately |
| P09 | Matched signed Pauli image against Qiskit Clifford | Stim matched task and MQT equivalence task separately |
| P10 | Produce, replay and produce+replay latency | Full developer lifecycle and controlled host |

Local Python 3.13 diagnostic: frozen wheel SHA256 d1a439909285da53cc5906c558e45f711847b1eff04eba5b0cd548f5ab33c1ab; 7072 step cases, 16 replay controls, 7 pairs per cell. Medians reference/candidate ms: 8/100 0.463318/0.446754, 64/1000 6.164226/5.528997, 256/1000 6.255413/5.760948, 1024/4096 46.641211/44.520533. Same generated evidence bytes. Shared host, not the supported Python version. Exact-head installed Python 3.12 qualification required on Linux, macOS and Windows. Candidate module SHA256 fd6d2ec5234087a2c6c916345da5c7d167a7010fde563b8b37bf9a5e7f7a37d4 (LF source).

No threshold is tuned on test output. Never compare a signed-image task with a
stronger certificate/rewrite/whole-circuit equivalence task as equal guarantees.
No new claims of formal Python certification. The parser optimization and
adaptive native reader remain in research #807 until a separate interface,
trust-boundary and cross-platform review. Do not merge or release automatically.

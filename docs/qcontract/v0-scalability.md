# V0 scalability and production qualification addendum

Owner direction: increase qubit capacity and pursue production quality.
Width of representation, exact verification, numerical execution and
hardware target are separate capacity claims; never infer one from another.

| Layer | Existing qualified/candidate scope | Proposed target and gate |
|---|---|---|
| Python ProgramIR | 64 wires | 1024-wire candidate; round-trip and high-index tests, digest compatibility for prior valid inputs |
| Sparse numerical execution | new candidate | structured low-support circuits through 1024 wires; max 65,536 active amplitudes and 4M logical updates; independent small dense oracle and exhaustion tests |
| Dense numerical execution | 12-wire reference in #564 | separate optimized array/native backend; target 24–30 only where memory/host permit; checked allocation and peak RSS |
| Clifford exact verification | packed 64-wire kernel | multiword bitsets/tableau at 128,256,512,1024; parity at <=64 and independent larger stabilizer oracles |
| General admitted Clifford+T verification | route-specific limits up to 64 wires | 128+ candidate, dependent on term/node growth; exact budget exhaustion remains inconclusive |
| Tensor network execution | not implemented | structured 100+ wire workloads, explicit bond dimension/error controls; feasibility first |
| Hardware execution | not implemented | backend capability negotiation and actual provider validation, not simulated hardware fidelity |

## Bounded production work
S01 (W03/W08): widen typed model; guard existing packed verifier explicitly;
sparse reference execution with no deliberate approximate pruning and
fixed support/work/output limits. Current candidate does not claim general
1024-qubit execution or exact verification beyond 64.
S02 (W08): vectorized/native dense statevector; memory budgeting, preflight,
subprocess enforcement, allocation failure behavior and independent oracle.
S03 (W05/W08): multiword Clifford tableau and stabilizer execution; test
random, graph and GHZ circuits at 64/128/256/512/1024; reject unsupported gates.
S04 (W05): multiword exact Clifford+T route; coefficient/term/node budgets,
replay and differential tests, structured 128+ cases; no general guarantee.
S05 (W10/W12): dedicated hardware measurements, concurrency, cancellation,
timeouts, peak memory, failed allocations, repeatability, packaging and
adversarial input; explicit supported profiles and production readiness review.
Tensor network and hardware features remain feasibility/post-V0 unless
owner explicitly expands the release scope with acceptance criteria.

Do not raise caps without measured evidence. Sparse state support can grow
exponentially even for wide Clifford circuits; reject instead of silently
approximating. Numerical execution is not mathematical proof. Work counters
are logical units, not hard CPU or memory caps. Native packed verification
remains limited to 64 wires until its representation and kernels are qualified.
The production target requires actual operational/resource qualification,
not just increased wire counts. No general production readiness claim.

# QContract — scientific manuscript outline (working draft)

Working title: Quantum Contract-First: bounded verification and replayable
evidence in a Python quantum software development workflow.

## Research question and contributions

Can explicit, independently specified mathematical contracts make admitted
quantum program behavior checkable during development? Describe (1) typed
immutable program/contract representation and bounded semantics; (2) scoped
exact verification and replayable Clifford evidence; (3) optional native
families; (4) a reproducible evaluation protocol and developer workflow.
Novelty and prior art are not established by this outline.

## Planned manuscript

1. Motivation and related work: compare quantum Hoare logic, QbC, QBricks,
   equivalence checking, stabilizer simulation and SDK testing. Verify
   primary publications, cite actual claims; no invented references.
2. Mathematical specification: quantify Transition versus StateEigen,
   admitted gate alphabet, resource semantics, four verdicts.
3. Architecture: immutable ProgramIR and ContractIR, independent replay,
   native trust boundary, explicit session policy.
4. Evaluation: exact-wheel comparison, dense/stabilizer oracle agreement,
   negative/malformed controls, installation matrix and raw performance
   data with matched workloads and evidence bytes.
5. Human/agent evaluation: report only completed independent studies.
6. Threats to validity and limitations: no general simulation at 1024 wires,
   no blanket superiority over Qiskit, no hardware validation, Lean models
   are not a proof of Python implementation; shared CI timing is diagnostic.
7. Reproduction: immutable commit, raw files, seeds, wheel hashes, manifests,
   environment and failure cases.

## Existing evidence ledger

- Frozen architecture #652, research #653, optimization #655.
- 46552201771: six cells, 336 timings; 1.49–5.04x paired session ratio
  versus frozen baseline in shared CI. Do not transfer numbers to the
  combined candidate until equivalence and relevant measurements are verified.
- 46551329651: installed differential 1,200 records and 6,000 mutations.
- 94 Lean declarations including auxiliaries, scoped model properties only.
- Dedicated-host replication, independent review and actual external trials
  are pending. No journal submission or release authorized.

Before submission: establish prior-art review, freeze evaluation protocol,
verify each quantitative claim from raw evidence, address authorship and
consent, and obtain owner approval.

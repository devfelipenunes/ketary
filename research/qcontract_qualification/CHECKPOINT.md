# Q01–Q08 scientific checkpoint (author-controlled, not external review)
Evidence research head 052270ecd47e96d75af95423601be7c4a587e5ae. Candidate 74c20302eeffe50aafb1b7c08872507cca4fe4ad. Lean 46524199236 green; original artifact 15427344250 SHA256 7faef7bcdb06b0a909d1c6c68ae9d10f6574e5f0a980e05303286c1a56a76b0e; CRC and all 22 members inspected. 88 distinct named declarations: 25 no axioms, 35 propext, 22 propext/Quot.sound, 6 propext/Classical.choice/Quot.sound. Six finite bridges passed. No sorryAx. Count includes auxiliary/congruence/reflexive results, not independent guarantees.

## Q02/Q03 claims and scope audit
| Formal modules | Runtime mapping | Missing proof |
|---|---|---|
| LocalPauli, ExactLocal, Connected, MatrixContext | wide_clifford.step / portable_clifford.independent_step | global complex matrix representation, general tensor reindexing; context congruence adds no independent local semantic law |
| WideModel, Refinement, Integrated, Bounds | models.Observable, wide_clifford.image | Python source semantics; unbounded maskView discards higher bits, bounds hypothesis essential |
| GeneratorReplay, WideGenerator | portable_clifford.independent_step and replay | global generator multiplication loop vs local projection/lift; actual parser and trace checking |
| TraceCodec, RestrictedJSON | models.canonical, portable_clifford.read_o/replay | lexing decimal strings/ASCII, full JSON keys, duplicates, digest, byte cap, actual serialization |
| VerifiedEnvelope | portable_clifford.replay | typed envelope accepts only matching goal, actual replay can be valid FAIL; actual identity fields, verdict, raw bytes and work exhaustion absent from model |
| Incremental, Qualification | next_session, _next_composition | trusted reuse assumption, actual key/cache implementation, native route; charge_independent is reflexive |
| QContractPilot | abstract contracts | complete ten-family contract semantics |
No claim of full implementation proof. Targeted boundary diagnostics check valid PASS, valid FAIL, wrong verdict, identity drift, duplicate key, noncanonical bytes, bool alias, mask overflow, budget and unsupported gate. The first local author-run ten cases passed on unsupported Python 3.13, and the workflow rechecks on 3.12. No runtime change.

## Q04 reproduce
Use the exact research checkout above and its original Lean toolchain; the qualification workflow archives source snapshots, original bridge reports and candidate wheel, and separately runs scope probes and a matched Qiskit diagnostic. The archive does not certify independent reproduction. To rerun existing proofs and bridges, dispatch the Lean workflow on the pinned research revision, or execute the commands in .github/workflows/qcontract-lean-pilot.yml from that checkout. Preserve exact hashes. Original qualification-manifest.json is an older checkpoint, not the new artifact.

## Q05 benchmark gate
Host cpqd065460 offline; no dedicated execution. Compare same signed Pauli image and gate list, replay order Heisenberg, Qiskit direct prepared Clifford vs cold construction, QContract direct path. Qiskit 2.6.2, Python 3.12; randomized paired timing order, 8 distinct signed inputs, raw times p50/p95. Shared CI five samples at widths 8/64 is a diagnostic only. Dedicated run: 100+ samples, pinned core, fixed thread env, idle host attestation, CPU governor, repeated sessions, same circuits and inputs, include prep cost separately, RSS/peak and existing session harness. No relative superiority claim or full-contract equivalence. Q05 remains open.

## Q06 independent review
INDEPENDENT_REVIEW.md is the handoff. No reviewer assigned or review received; require reviewer identity, conflict statement, own reproducible adversarial cases, severity and disposition. Do not mark external gate passed from author-run CI.

## Q07 proposed physical pilot
Eight Bell/GHZ circuits x 1024 shots (8192 proposed, not approved or submitted). Measure ZZ on logical wires 0,1; global X on all wires; phase +/-; correct signed parity is success. Use exact one-sided binomial tests of p<=0.75, per-test alpha .05/8, Bonferroni FWER <= .05. At 1024 shots minimum 803 correct parity outcomes per test (tail .00580741076; 802 tail .00716070003). All eight required for proposed pilot success; retain failures and all raw counts; no postselection or adaptive stopping. This is a proposed protocol, not a physical result; freeze layout, calibration, quota and shot/cost authorization before provider submission. Shot dependence/drift can invalidate simple binomial assumptions; report as conditional model, consider repeated batches. No provider calls.

## Q08 independent LLM pilot
Preserve 10 matched blocks x three arms, balanced order (30 slots). Primary: blinded independent oracle task correctness, paired C vs B comparison; secondary C vs A, failure rejection, time/tokens. Freeze held-out tasks, model exact version, budgets, rubric, random seed and scoring policy before execution. Treat timeouts as failures; report all outcomes and paired effect, exploratory exact sign test for discordant pairs, no broad superiority claim with 10 blocks. Reviewer controls hidden oracle and task hash. 0 real trials, no provider calls or paid execution.

External comparator QBricks remains nonreproducible (historical CVC4 missing, TLS/404); Silq smoke only. Candidate untouched; external gates not waived.

## Round 33 Q05/Q07 extension
Six shared-runner matrix cells (8/64/256 wires x 128/1024 gates), three fixed seeds per cell, 40 randomized paired observations per seed, raw timing order, prepared/cold Qiskit and direct QContract. 720 paired samples and 2160 timed routes proposed, 432 preflight oracle checks. QContract inputs prebuilt; Qiskit parses label inside timed region; not a fully symmetric API boundary and no dedicated host, confidence or superiority claim. Offline physical builder emits eight logical QASM3 files with hashes, logical measurement wire mapping, synthetic transpilation and ideal checks. Synthetic exact-binomial threshold and malformed-count checks; no IBM access, target, job or actual counts. Both workflows are research only.
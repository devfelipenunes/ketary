# V0 acceptance ledger — final closure baseline

Baseline: `f70bcd6aa28b09cfc29119f01780a2e5d4be9bc7` (#590 merged).
This is an engineering assessment of the 60 items in [V0 roadmap](v0-roadmap.md),
not a formal independent audit. A verified item has direct scoped evidence;
partial means at least one acceptance clause is still missing; pending means
no complete qualification; external means external evaluation or infrastructure
is needed. No package-level gate or release is inferred from individual items.
No change to the V0 scope. Reconcile the historical 121-item register separately.

Counts: 42 partial, 3 pending, 10 verified, 5 external (60 total).

| ID | Final front | Status | Evidence or remaining acceptance |
|---|---|---|---|
| W01.01 | F01/F08 | partial | #567/#569/#574/#578/#582/#585/#588/#589/#590 integrated; exact-head merged qualification and remaining duplicate reconciliation |
| W01.02 | F01/F08 | pending | 121-item register/20 audit IDs not fully reconciled |
| W01.03 | F01/F08 | partial | ADR exists; source layout remains staged and owner sign-off outstanding |
| W01.04 | F01/F08 | partial | preview docs and capability CLI; final public allowlist and compatibility policy |
| W01.05 | F01/F08 | partial | frozen MQT/Stim fixtures; controlled performance and onboarding missing |
| W02.01 | F01/F02 | partial | source allowlists and staged wheels, not canonical source migration |
| W02.02 | F01/F02 | partial | #588 optional Qiskit; private legacy bridge still used |
| W02.03 | F01/F02 | partial | typed ProgramIR and packed protocol; review remaining legacy interfaces |
| W02.04 | F01/F02 | partial | wheel/ABI/RECORD audits; deterministic full bundle and dependency closure outstanding |
| W02.05 | F01/F02 | partial | ten typed domains installed; 25 workload migration parity not fully established |
| W03.01 | F01/F03 | partial | ProgramIR v1, finite gate/Pauli semantics, Lean local theorem; formal matrix embedding incomplete |
| W03.02 | F01/F03 | verified | immutable width-safe ProgramIR, Circuit snapshots, operation validation #569/#588 |
| W03.03 | F01/F03 | partial | explicit remapping and composition; typed modules, repetition and provenance outstanding |
| W03.04 | F01/F03 | partial | adjoint/phase helpers and ancilla example; scoped module contracts not complete |
| W03.05 | F01/F03 | partial | canonical JSON and roundtrip controls; full migration coverage not established |
| W04.01 | F03/F04 | verified | Observable retains explicit width, mismatch rejected in typed model #569 |
| W04.02 | F03/F04 | partial | ten families typed, exact constants; semantic obligation IDs outstanding |
| W04.03 | F03/F04 | verified | bounded versioned JSON, canonical hashing and negative controls #569/#588 |
| W04.04 | F03/F04 | partial | separate ContractIR and reference digests; explicit policy binding incomplete |
| W04.05 | F03/F04 | partial | named claims, typed models and CLI; stable diagnostics and compatibility review |
| W05.01 | F03/F06 | partial | historical policy data and selector; cost-based policy review |
| W05.02 | F03/F06 | partial | #582 deterministic selector and override; fixed-policy and budget accounting review |
| W05.03 | F03/F06 | partial | logical quotas and backend caps; preparation, memory and process accounting incomplete |
| W05.04 | F03/F06 | partial | historical non-Clifford recovery controls; matched policy/cost acceptance needs ledger |
| W05.05 | F03/F06 | verified | #583 finite exact phase and even controlled phase with full-column controls; arbitrary angles excluded |
| W06.01 | F04/F06 | partial | #588 portable report for Clifford only; native other families lack common envelope |
| W06.02 | F04/F06 | verified | #578/#585/#588 Transition/StateEigen independent replay and partial/invalid controls |
| W06.03 | F04/F06 | partial | native exact family controls, not all independent recomputation in unified reports |
| W06.04 | F04/F06 | partial | CLI status explanations; structured issue codes and source context incomplete |
| W06.05 | F04/F06 | partial | tamper tests and bounds; broader systematic malformed-input testing |
| W07.01 | F04 | verified | #582 two-certificate sequential composition with signed intermediate identity and negatives |
| W07.02 | F04 | partial | #589 compute-copy-uncompute example; reusable module clean-subspace contract rules incomplete |
| W07.03 | F04 | partial | inverse rewrite evidence and resource counts; general pass interface incomplete |
| W07.04 | F04 | verified | #574 inverse cancellation with independent replay and full-column checks |
| W07.05 | F04 | partial | #583 final verification and digest binding; target mapping and native checked lifecycle not qualified |
| W08.01 | F03/F07 | verified | #569/#583 bounded local dense/sparse execution and seeded sampling in admitted scope |
| W08.02 | F03/F07 | partial | common sampling/expectation operations exist; typed protocol and errors not frozen |
| W08.03 | F03/F07 | partial | #583 static Qiskit adapter roundtrip; optional execution adapter not qualified |
| W08.04 | F03/F07 | verified | #585 36 static OpenQASM roundtrips and six negative cases |
| W08.05 | F03/F07 | partial | #583 checked local workflow; hardware adapter interface not yet qualified |
| W09.01 | F07 | verified | #583 seven-command CLI and installed controls |
| W09.02 | F07 | partial | #589 pytest examples installed; reusable downstream CI/report export template outstanding |
| W09.03 | F07 | partial | preview guide and example README; full versioned API/migration/troubleshooting |
| W09.04 | F07 | partial | #589 three projects validated; full 25-application migration not reconciled |
| W09.05 | F07 | external | independent first-use without maintainer not performed |
| W10.01 | F05 | partial | pinned MQT and Stim manifests; host affinity and all matched budgets incomplete |
| W10.02 | F05 | partial | Stim/native overlap and historical benchmarks; MQT QCEC/QuCheck matched comparison pending |
| W10.03 | F05 | partial | #590 30/36 distinct MQT circuits in five families; Benchpress subset pending |
| W10.04 | F05 | external | #100 dedicated host and repeated controlled profiles; owner decision if unavailable |
| W10.05 | F05 | partial | raw reports and prior-art research; unified public comparison and losses matrix pending |
| W11.01 | F07/F08 | partial | versioned read-only CLI and typed contract IDs; final schema review |
| W11.02 | F07/F08 | external | #559 audit fixtures exist; independent reviewer and held-out tasks not frozen |
| W11.03 | F07/F08 | external | 5 developers and 30 actual agent trials not performed |
| W11.04 | F07/F08 | partial | install/example docs; pilot onboarding and migration guide incomplete |
| W11.05 | F07/F08 | external | feedback and consented aggregate not collected |
| W12.01 | F02/F06/F08 | partial | local name/license and metadata; final dependency/governance/security review and owner approval |
| W12.02 | F02/F06/F08 | partial | installed three-platform wheels; #591 one-command bundle candidate pending; SBOM/security review |
| W12.03 | F02/F06/F08 | pending | RC freeze, exact merged tree qualification and remaining P0 gates |
| W12.04 | F02/F06/F08 | pending | dry-run, rollback and owner-approved release; no publication authorized |
| W12.05 | F02/F06/F08 | partial | post-V0 non-goals documented; owner decision and final release limits pending |

## Final fronts and stop criteria

F01 canonical architecture and historical reconciliation; F02 one-command
distribution; F03 exact semantics and bounded engine policies; F04
contracts/evidence/compile; F05 independent benchmark; F06 resource/security
qualification; F07 docs and developer workflows; F08 integrated RC and
external sign-off. Each iteration must close a specific outstanding
criterion or record the failed hypothesis and blocker. Do not add unrelated
features. External studies and controlled hardware must not be fabricated.
Production and public publication require owner approval. 

Next evidence must be linked to its exact head and tested scope. Do not
silently reinterpret partially supported profiles as full coverage.

## Iteration 2 evidence (not a new scope or release sign-off)

- #591 merged at 22ae33a8df754258cbdc18d2aa7eba485cb9e195, 35/35
  workflows. One-command local three-wheel bundle, trusted manifest hash
  checks and installed ten-family qualification. W02.04/W12.02 remain
  partial: full dependency/SBOM/security and canonical-layout gates remain.
- #592 merged at e6bc4f43644bf46cf2fdf909181a151c8150b8b1, 2/2 workflows.
  The table is a conservative baseline, not completion of the 121-item audit.
- #594 merged at 887ef826c883f94cd7116cbbc545578bb934375c, 3/3 workflows.
  W09.02 verified in the local Clifford preview profile: downstream pytest
  helper retains a report and fails closed when replay does not establish
  PASS, installed tests and CI example. W09.03/W09.05 still partial/external.
- #595 merged at 8f152e83e6aa03048e08875201f9874e273f119d, 5/5 workflows.
  W10.02 remains partial: 36 matched Clifford equivalence pairs with QCEC,
  no disagreement or inconclusive; not all QuCheck/benchmark scopes met.
- #593 5/5 workflows, source and fixtures recovered in #598 because of
  overlapping bundle changes; require qualification of the combined tree.
- #596 execution limits and #597 component inventory are candidates, not
  complete operational or security qualification.

Updated scoped assessment after #594: 11 verified, 41 partial, 3 pending,
5 external (60 total). Original table is retained as the baseline.
No public release or external user evidence.

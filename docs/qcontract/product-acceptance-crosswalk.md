# Product consolidation — 60-criterion evidence crosswalk

This is a conservative engineering desk review, not independent sign-off. All 60 roadmap IDs matched the existing ledger one-to-one. Carry forward Cycle 12 scoped statuses; no criterion upgraded on the basis of a new draft. Baseline #657 `60f7e2a34174c759e88d951125e370ab032a8a93` has 16/16 workflows. #659 runtime results pending.

| ID | Carried disposition | Existing evidence / latest observation |
|---|---|---|
| W01.01 | partial | #567/#569/#574/#578/#582/#585/#588/#589/#590 integrated; exact-head merged qualification and remaining duplicate reconciliation #657 exact-head 16/16; final merged tree and required-check configuration still open. |
| W01.02 | verified | Scoped upgrade already recorded in acceptance ledger Cycle 12 / iteration 2. |
| W01.03 | partial | ADR exists; source layout remains staged and owner sign-off outstanding |
| W01.04 | partial | preview docs and capability CLI; final public allowlist and compatibility policy #659 first rehearsal 3/3 OS; final API and approval open. |
| W01.05 | partial | frozen MQT/Stim fixtures; controlled performance and onboarding missing |
| W02.01 | verified | Scoped upgrade already recorded in acceptance ledger Cycle 12 / iteration 2. |
| W02.02 | partial | #588 optional Qiskit; private legacy bridge still used #656/#657 retired private frontend removed; remaining typed interfaces and actual relocated runtime gate. |
| W02.03 | partial | typed ProgramIR and packed protocol; review remaining legacy interfaces |
| W02.04 | partial | wheel/ABI/RECORD audits; deterministic full bundle and dependency closure outstanding #657 9 wheels/255 RECORD rows, two pure wheels match OS; native binary reproducibility not established. |
| W02.05 | partial | ten typed domains installed; 25 workload migration parity not fully established #657 25 applications/157 cases per OS and ten domains; #659 relocated runtime pending; full authoring not implied. |
| W03.01 | partial | ProgramIR v1, finite gate/Pauli semantics, Lean local theorem; formal matrix embedding incomplete |
| W03.02 | verified | immutable width-safe ProgramIR, Circuit snapshots, operation validation #569/#588 |
| W03.03 | partial | explicit remapping and composition; typed modules, repetition and provenance outstanding |
| W03.04 | partial | adjoint/phase helpers and ancilla example; scoped module contracts not complete |
| W03.05 | partial | canonical JSON and roundtrip controls; full migration coverage not established |
| W04.01 | verified | Observable retains explicit width, mismatch rejected in typed model #569 |
| W04.02 | partial | ten families typed, exact constants; semantic obligation IDs outstanding |
| W04.03 | verified | bounded versioned JSON, canonical hashing and negative controls #569/#588 |
| W04.04 | partial | separate ContractIR and reference digests; explicit policy binding incomplete |
| W04.05 | partial | named claims, typed models and CLI; stable diagnostics and compatibility review |
| W05.01 | partial | historical policy data and selector; cost-based policy review |
| W05.02 | partial | #582 deterministic selector and override; fixed-policy and budget accounting review |
| W05.03 | partial | logical quotas and backend caps; preparation, memory and process accounting incomplete |
| W05.04 | partial | historical non-Clifford recovery controls; matched policy/cost acceptance needs ledger |
| W05.05 | verified | #583 finite exact phase and even controlled phase with full-column controls; arbitrary angles excluded |
| W06.01 | partial | #588 portable report for Clifford only; native other families lack common envelope |
| W06.02 | verified | #578/#585/#588 Transition/StateEigen independent replay and partial/invalid controls |
| W06.03 | partial | native exact family controls, not all independent recomputation in unified reports |
| W06.04 | partial | CLI status explanations; structured issue codes and source context incomplete |
| W06.05 | partial | tamper tests and bounds; broader systematic malformed-input testing |
| W07.01 | verified | #582 two-certificate sequential composition with signed intermediate identity and negatives |
| W07.02 | partial | #589 compute-copy-uncompute example; reusable module clean-subspace contract rules incomplete |
| W07.03 | partial | inverse rewrite evidence and resource counts; general pass interface incomplete |
| W07.04 | verified | #574 inverse cancellation with independent replay and full-column checks |
| W07.05 | partial | #583 final verification and digest binding; target mapping and native checked lifecycle not qualified |
| W08.01 | verified | #569/#583 bounded local dense/sparse execution and seeded sampling in admitted scope |
| W08.02 | partial | common sampling/expectation operations exist; typed protocol and errors not frozen |
| W08.03 | partial | #583 static Qiskit adapter roundtrip; optional execution adapter not qualified |
| W08.04 | verified | #585 36 static OpenQASM roundtrips and six negative cases |
| W08.05 | partial | #583 checked local workflow; hardware adapter interface not yet qualified |
| W09.01 | verified | #583 seven-command CLI and installed controls |
| W09.02 | verified | Scoped upgrade already recorded in acceptance ledger Cycle 12 / iteration 2. |
| W09.03 | partial | preview guide and example README; full versioned API/migration/troubleshooting #657 installed examples and first-use guide; final names and versioned docs remain. |
| W09.04 | partial | #589 three projects validated; full 25-application migration not reconciled #657 25/157 bridge preparation parity; final authoring scope remains. |
| W09.05 | external | independent first-use without maintainer not performed |
| W10.01 | partial | pinned MQT and Stim manifests; host affinity and all matched budgets incomplete |
| W10.02 | partial | Stim/native overlap and historical benchmarks; MQT QCEC/QuCheck matched comparison pending |
| W10.03 | verified | Scoped upgrade already recorded in acceptance ledger Cycle 12 / iteration 2. |
| W10.04 | external | #100 dedicated host and repeated controlled profiles; owner decision if unavailable |
| W10.05 | partial | raw reports and prior-art research; unified public comparison and losses matrix pending |
| W11.01 | partial | versioned read-only CLI and typed contract IDs; final schema review |
| W11.02 | external | #559 audit fixtures exist; independent reviewer and held-out tasks not frozen |
| W11.03 | external | 5 developers and 30 actual agent trials not performed |
| W11.04 | partial | install/example docs; pilot onboarding and migration guide incomplete |
| W11.05 | external | feedback and consented aggregate not collected |
| W12.01 | partial | local name/license and metadata; final dependency/governance/security review and owner approval |
| W12.02 | partial | installed three-platform wheels; #591 one-command bundle candidate pending; SBOM/security review #657 three OS qualified, inventory/OSV scoped; #659 install lifecycle pending. |
| W12.03 | pending | RC freeze, exact merged tree qualification and remaining P0 gates #657 draft, no merged RC and external gates remain. |
| W12.04 | pending | dry-run, rollback and owner-approved release; no publication authorized Local metadata rehearsal only; no registry approval. |
| W12.05 | partial | post-V0 non-goals documented; owner decision and final release limits pending |

Counts: {"partial":39,"verified":14,"external":5,"pending":2}. No new approval, no scope change, no external evaluation. Review retirement manifest and required checks separately before promotion.

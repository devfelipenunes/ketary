# Historical acceptance crosswalk — V0

Baseline `4813cb3047e45b70434c40326ecfe11881b7f8da`. Source: [121-delivery execution register](../qcontract-alpha-execution-register.md) and [V0 roadmap](v0-roadmap.md). All 121 historical IDs are mapped individually to one or more existing criteria. Historical status and original requirement are preserved verbatim. Evidence / next action remains in the original register; a mapping is not a new verdict, acceptance or supersession. The audit IDs use a separate namespace from the historical register. The 20 audit mappings below reproduce the existing package-level crosswalk, not independently recovered audit findings.

Historical status counts: {"E":14,"I":83,"P":21,"X":3}. Do not treat E as current release qualification. No deferred requirement is silently removed. For example D19/D21 syntax experiments are deferred or constrained by V0 ordinary Python-only policy; owner decision remains required on any incompatibility. W01.02 requires reviewer reconciliation of these mappings and unresolved gates.

| Historical ID | Historical status | Original task | V0 criteria |
|---|---|---|---|
| A01 | E | exact A4 artifact and namespace audit. | W01.01, W12.02 |
| A02 | E | complete #528 required checks and dependency audit, inspect failures. | W12.02, W12.03 |
| A03 | I | merge preserving ancestry; verify main tree and post-merge gates. | W01.01, W12.03 |
| A04 | E | close only #512–527 confirmed ancestors; no branch deletion until review. | W01.01 |
| A05 | I | separate runtime, independent checker, adapter and lab boundaries; inventory imports. | W02.01, W02.02 |
| A06 | P | canonical package source layout, avoid generated AST extraction long term; parity with A4. | W02.01, W02.05 |
| A07 | P | move legacy SDK adapters out of runtime; stable internal packed representation. | W02.02, W02.03 |
| A08 | I | architecture ADR and supported gate/domain/limit matrix. | W01.03, W01.04 |
| A09 | I | stable versioning/changelog and backwards compatibility decision. | W12.01 |
| A10 | P | public namespace/license review, no registry upload without owner approval. | W12.01, W12.04 |
| D01 | I | named transition with before/after, preserve existing Contract API. | W04.02, W04.05 |
| D02 | I | invariant constructor and explicit all-input scope. | W04.02, W04.04 |
| D03 | I | zero-input stabilizer constructor and scope contrast lesson. | W04.02, W09.03 |
| D04 | I | clean-ancilla constructor with explicit initialized-input assumptions. | W03.04, W07.02 |
| D05 | I | named plan, bounded batch, duplicate names rejected, no hidden resource increase. | W04.03, W04.05, W05.03 |
| D06 | I | explain() meaningful status, domain, route, snapshot and obligation. | W06.04 |
| D07 | I | require() rejects FAIL, INCONCLUSIVE and UNSUPPORTED distinctly in text. | W04.05, W09.02 |
| D08 | I | public type design, static checker and width-safe Pauli labels; wire-order tests. | W04.01, W04.05 |
| D09 | I | typed local Pauli builders X/Z/Y(wire), tensor and signs without ambiguous label order. | W04.01 |
| D10 | I | rational sums ergonomic constructors and canonicalization. | W04.02, W04.05 |
| D11 | I | clean-input equivalence/action and strict phase named forms. | W04.02, W08.03 |
| D12 | I | separability cuts and Z branch probability/unnormalized expectation vocabulary. | W04.02, W09.03 |
| D13 | I | noise and QEC vocabulary; code-only vs circuit-bound explicit. | W04.02, W12.05 |
| D14 | I | structured result/error classes, machine-readable diagnostics, no bool ambiguity. | W04.05, W06.04 |
| D15 | I | minimal counterexample explanation incl. basis axes and exact residual. | W06.04 |
| D16 | P | explicit composition and stage refinement with sound propagation of assumptions. | W07.01, W07.02 |
| D17 | P | immutable plan and versioned, canonical JSON representation; safe schema validation. | W04.03 |
| D18 | I | pytest integration, strict CI policy with explicit unsupported/inconclusive behavior. | W09.02 |
| D19 | P | optional decorator syntax experiment; no implicit hardware run or hidden work. | W12.05 |
| D20 | I | execution bridge example: same immutable snapshot, verify before executing, reject mismatch. | W07.05, W08.05 |
| D21 | P | compare current constructor vs named/fluent/decorator styles with users; choose one primary syntax, avoid redundant public DSLs. | W09.05, W12.05 |
| D22 | I | API acceptance: all ten families, valid/invalid examples, typed API, understandable errors, no private imports. | W02.05, W04.05 |
| T01 | I | one command local install on each qualified OS; clean environment tutorial. | W12.02, W09.03 |
| T02 | I | first proof with H, one Pauli, predicted outcome. | W09.03 |
| T03 | I | Bell correlations, deliberate phase mutation, all-input vs zero-input example. | W09.04 |
| T04 | I | ancilla leak example and clean uncomputation. | W09.04, W07.02 |
| T05 | I | distinguish phase-insensitive equivalence and strict equality. | W09.03 |
| T06 | I | demonstrate non-Clifford limits, INCONCLUSIVE is not FAIL. | W09.03 |
| T07 | I | QEC code/error set and measurement instrument examples. | W09.03 |
| T08 | I | pytest + GitHub Actions minimal integration guide. | W09.02 |
| T09 | I | reference per contract: signature, equation, scope, resources, examples, limitations. | W09.03, W04.02 |
| T10 | I | explanations: Pauli matrices, signed masks, conjugation, tableau, Q(sqrt2), exact vs numerical. | W03.01, W09.03 |
| T11 | I | flow diagrams and notebook exercises: predict, run, inspect, modify, explain. | W09.03, W09.04 |
| T12 | I | troubleshooting, error glossary, FAQ, migration from old API. | W09.03 |
| T13 | I | run every tutorial in CI from installed wheels; no stale notebooks. | W09.03, W12.03 |
| T14 | I | documentation built under Diataxis (tutorial/how-to/reference/explanation). | W09.03 |
| T15 | P | first-contract target <10 min as study hypothesis, measure not assert. | W09.05 |
| B101 | E | cached inverse Clifford comparison, preserve raw samples and losses. | W10.02, W10.05 |
| B102 | E | state comparisons vs StabilizerState and inverse (not dense only). | W10.02 |
| B103 | E | fix pauli-prop tuple and truncation handling; 30 near-Clifford cases. | W05.04, W10.02 |
| B104 | P | add numerical preparation split vs prepared operator propagation; no numerical result promoted to exact. | W05.03, W10.01 |
| B201 | E | batched exact Clifford state expectation prototype (48 cases, thresholds). | W05.01, W10.02 |
| B202 | E | profile losing 2-wire/64-contract Python report workload. | W05.03, W10.05 |
| B203 | I | integrate state route only after independent replay, full status/expectation parity and no budget borrowing. | W05.02, W06.02 |
| B204 | I | optional compact diagnostic/verdict mode; never map INCONCLUSIVE to false property. | W06.01, W06.04 |
| B205 | I | slots/validated immutable plans, eliminate duplicate hashing/admission, compare to A4. | W03.05, W05.03 |
| B206 | P | packed batch and SIMD/lookup select only where measured useful. | W05.01, W02.03 |
| B207 | I | micro/macro profiling (FFI, hashing, report, preparation, allocation), inspect negative cases. | W05.03, W10.04 |
| B208 | I | paired held-out comparisons and regression gate. | W10.01, W10.04 |
| B301 | I | T-count 0/4/8/12/16/24/32, depth, support size, topology and T density. | W05.01, W05.04 |
| B302 | I | Aer MPS, stabilizer, extended stabilizer and statevector comparisons at matched accuracy. | W10.02 |
| B303 | I | disconnected factorization, low entanglement, high entanglement, graph/brickwork/Ising. | W05.04, W10.02 |
| B304 | I | term growth, cone reduction, cancellation, block-Clifford aggregation, exact arithmetic limits. | W05.04 |
| B305 | P | >64 multiword representation feasibility; only Alpha blocker if declared support demands it. | W01.04, W05.04 |
| B306 | I | coverage/time/memory curves, timeout and inconclusive counts. | W05.03, W10.04 |
| B401 | I | GHZ/BV/Deutsch-Jozsa, phase kickback, QFT Clifford+T subsets, arithmetic/uncomputation. | W10.03, W09.04 |
| B402 | I | QCEC equivalence with semantic mutants, equal rewrites, phase changes, dense small oracle. | W10.02 |
| B403 | P | use public held-out MQT/real Qiskit circuits within admitted alphabet; provenance and license. | W10.03 |
| B404 | P | transpile before/after, preserve strict phase decision; no silent approximate transpilation. | W07.05, W08.03 |
| B405 | I | mutation operators: wrong wire/gate/sign/control, dropped entangler, missing uncompute; label equivalent mutants. | W06.05, W10.02 |
| B406 | I | record sensitivity, false positives, inconclusive rate and coverage; no false verdict in corpus. | W10.05 |
| B501 | E | exact rational Pauli sums vs dense operator. | W06.03 |
| B502 | E | finite Pauli mixtures vs matching density-channel model; no general CPTP claim. | W06.03, W12.05 |
| B503 | E | Z measurement branches, branch probability and unnormalized expectations, zero-probability cases. | W06.03, W12.05 |
| B504 | I | stabilizer code commutation/independence and recovery table, repetition/Steane examples. | W06.03, W09.04 |
| B505 | I | partial replay limitations per domain; compare independent algorithms when available. | W06.03 |
| B601 | I | benchmark manifest seeds, versions, source SHA, CPU/threads/affinity, host isolation. | W10.01 |
| B602 | P | fixed dedicated CPU, repeated fresh processes, warm/cold, p50/p95 and confidence intervals. | W10.04 |
| B603 | P | peak RSS and logical budget accounting; actual subprocess timeout/memory limits. | W05.03, W10.04 |
| B604 | I | matched outputs and comparable setup, record negative results, held-out seeds. | W10.01, W10.05 |
| B605 | X | independent replication on controlled hardware (requires access); shared CI not certification. | W10.04 |
| B701 | E | design external evaluation against pytest/Qiskit, tasks and consent protocol. | W11.02 |
| B702 | I | usability tasks: first contract, diagnose mutation, ancilla, integrate CI; compare syntax options. | W11.03, W09.05 |
| B703 | X | record completion, time, errors, perceived ease, learning, not only satisfaction. | W11.03, W11.05 |
| B704 | X | recruit 5–10 external developers and two reviewers; no invented participants or results. | W11.02, W11.03 |
| B705 | P | anonymized evidence, publish limitations and changes; adoption is not guaranteed. | W11.05 |
| B706 | I | scientific contribution matrix against QBricks/QbC/Hoare/Stim/QCEC/QuCheck and related work. | W10.05 |
| C01 | E | inspect 32 research-related workflows in candidate; 31 broad/narrow research and alpha entries. | W02.01, W12.03 |
| C02 | E | repeated broad path triggers and repeated native builds identified. | W02.01, W12.03 |
| C03 | I | inventory test entrypoint, domain, oracle, fixture, mutation, platform, dependency and runtime. | W02.05, W12.03 |
| C04 | I | map coverage to replacement tests; exact independent oracles and negative controls mandatory. | W02.05, W12.03 |
| C05 | I | retain legacy SDK regression and native dependency audit required checks. | W12.02, W12.03 |
| C06 | I | build once per OS/ABI/commit; reuse verified artifacts, not cross-commit binaries. | W02.04 |
| C07 | I | group short core tests; parallelize independent expensive suites; measure queue vs execution. | W12.03 |
| C08 | I | PR fast gate: admission, exact math, witnesses, replay, FFI, public smoke, typing, examples, dependency audit. | W12.03 |
| C09 | I | research extended gate: historical R5–R32 corpus, differential/metamorphic, resource/security and algorithms. | W12.03 |
| C10 | I | performance separate workflow; manual/controlled trigger, not unconditional on docs changes. | W10.04, W12.03 |
| C11 | I | nightly/release full historical regressions and reproducibility; keep old evidence. | W12.03 |
| C12 | P | branch protection inventory and stable required check names before narrowing filters. | W12.03 |
| C13 | P | explicit always-run aggregator; skip optional jobs with documented dependency mapping. | W12.03 |
| C14 | I | concurrency per workflow/ref for superseded commits only; never cancel a final candidate blindly. | W12.03 |
| C15 | I | pin actions/dependencies and read-only permissions; no publishing credentials in tests. | W12.02, W12.03 |
| C16 | I | compare old/new exact-head test IDs, verdicts, failure injection, time and compute; no weaker coverage. | W02.05, W12.03 |
| C17 | P | only then disable redundant automatic triggers, archive scripts and remove unreachable runtime modules. | W02.01, W12.03 |
| C18 | I | no blanket deletion, no removal of unique mathematical or security coverage, preserve rollback. | W01.01, W12.03 |
| C19 | I | target: >=50% fewer redundant builds and >=30% PR wall time reduction; measure actual results. | W12.03 |
| C20 | P | release gate includes all required checks and slow-suite exact head, regardless of fast CI outcome. | W12.03 |
| M01 | I | exact semantic specification for each domain, proof sketches, assumptions. | W03.01, W04.02 |
| M02 | I | independent replay for newly optimized state route and mixed requests. | W06.02 |
| M03 | I | witness verification and adversarial tampering, canonical IDs and scope binding. | W06.05 |
| M04 | I | distinguish invalid evidence, unsupported replay and insufficient budget. | W06.01, W06.02 |
| M05 | I | domain admission and strict builtin validation, bounded resource extraction. | W03.02, W04.03 |
| M06 | I | no arbitrary Python sandbox claim; inspect custom gate normalization and concurrency. | W06.05, W08.03 |
| M07 | I | differential/property-based fuzz, shrink counterexamples, persist regression fixtures. | W06.05 |
| M08 | I | memory, time, coefficient growth and logical budget audit; no false precision. | W05.03 |
| M09 | I | dependency vulnerabilities, SBOM/NOTICE, build provenance and legal review. | W12.01, W12.02 |
| M10 | I | portable Linux/macOS/Windows artifact matrix; test oldest declared targets; Python/ARM scope explicit. | W02.04, W12.02 |
| M11 | I | deterministic pure Python wheel cross-host, native reproducibility per target and independent builds. | W02.04 |
| M12 | I | reproducible docs, API stubs, sdist/wheel and packaging from clean checkout. | W09.03, W12.02 |
| M13 | I | contribution guide, license, security reporting, scope/limitations and changelog. | W12.01 |
| M14 | P | signed/tagged local Alpha candidate only after owner approval; no public registry reservation. | W12.04 |

## Original audit namespace (20 IDs)

| Audit ID | Roadmap destination |
|---|---|
| audit:M01 | W05 |
| audit:M02 | W05 |
| audit:M03 | W05.05/W12.05 |
| audit:M04 | W07 |
| audit:M05 | W08/W12.05 |
| audit:L01 | W03/W04 |
| audit:L02 | W03/W04 |
| audit:L03 | W03/W04 |
| audit:L04 | W03/W04 |
| audit:C01 | W06 |
| audit:C02 | W06 |
| audit:C03 | W06 |
| audit:C04 | W06 |
| audit:A01 | W02/W12 |
| audit:A02 | W02/W12 |
| audit:A03 | W02/W12 |
| audit:A04 | W10 |
| audit:I01 | W11 |
| audit:I02 | W11 |
| audit:I03 | W11 |

## Reconciliation rules

- Preserve historical exact-head artifacts and all unresolved acceptance clauses.
- Do not infer one-to-one equivalence between historical and V0 tasks. Broad CI work maps to existing release gate W12.03 without relaxing any original requirement.
- Validate mappings against source IDs and the closed V0 roadmap; independent audit sign-off, external evaluation and release approval remain separate.

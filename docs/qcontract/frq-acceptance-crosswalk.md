# FRQ R02 — acceptance crosswalk

Historical statuses reconciled from the baseline and explicitly recorded updates after #594 and Cycle 12. The 60 original requirements are unchanged. New evidence narrows scope but does not automatically promote partial, pending or external criteria. This is not independent sign-off.

Counts: 39 partial, 14 verified, 5 external, 2 pending. Verified = scoped historical acceptance, not release readiness.

| ID | Status | Historical requirement/evidence | FRQ R02 evidence or remaining boundary |
|---|---|---|---|
| W01.01 | partial | #567/#569/#574/#578/#582/#585/#588/#589/#590 integrated; exact-head merged qualification and remaining duplicate reconciliation | #805; #806 repository surface, manifest and exact-head CI |
| W01.02 | verified | 121-item register/20 audit IDs not fully reconciled | #805; #806 repository surface, manifest and exact-head CI |
| W01.03 | partial | ADR exists; source layout remains staged and owner sign-off outstanding | #805; #806 repository surface, manifest and exact-head CI |
| W01.04 | partial | preview docs and capability CLI; final public allowlist and compatibility policy | #805; #806 repository surface, manifest and exact-head CI |
| W01.05 | partial | frozen MQT/Stim fixtures; controlled performance and onboarding missing | #805; #806 repository surface, manifest and exact-head CI |
| W02.01 | verified | source allowlists and staged wheels, not canonical source migration | #806 canonical wheel normalization and 132 RECORD entries; native/source scope not expanded |
| W02.02 | partial | #588 optional Qiskit; private legacy bridge still used | #806 canonical wheel normalization and 132 RECORD entries; native/source scope not expanded |
| W02.03 | partial | typed ProgramIR and packed protocol; review remaining legacy interfaces | #806 canonical wheel normalization and 132 RECORD entries; native/source scope not expanded |
| W02.04 | partial | wheel/ABI/RECORD audits; deterministic full bundle and dependency closure outstanding | #806 canonical wheel normalization and 132 RECORD entries; native/source scope not expanded |
| W02.05 | partial | ten typed domains installed; 25 workload migration parity not fully established | #806 canonical wheel normalization and 132 RECORD entries; native/source scope not expanded |
| W03.01 | partial | ProgramIR v1, finite gate/Pauli semantics, Lean local theorem; formal matrix embedding incomplete | #806 finite matrix oracle (300 circuits repeated on three OS); no full formal embedding |
| W03.02 | verified | immutable width-safe ProgramIR, Circuit snapshots, operation validation #569/#588 | #806 finite matrix oracle (300 circuits repeated on three OS); no full formal embedding |
| W03.03 | partial | explicit remapping and composition; typed modules, repetition and provenance outstanding | #806 finite matrix oracle (300 circuits repeated on three OS); no full formal embedding |
| W03.04 | partial | adjoint/phase helpers and ancilla example; scoped module contracts not complete | #806 finite matrix oracle (300 circuits repeated on three OS); no full formal embedding |
| W03.05 | partial | canonical JSON and roundtrip controls; full migration coverage not established | #806 finite matrix oracle (300 circuits repeated on three OS); no full formal embedding |
| W04.01 | verified | Observable retains explicit width, mismatch rejected in typed model #569 | #806 portable/nonportable comparisons and replay; stable schema review still required |
| W04.02 | partial | ten families typed, exact constants; semantic obligation IDs outstanding | #806 portable/nonportable comparisons and replay; stable schema review still required |
| W04.03 | verified | bounded versioned JSON, canonical hashing and negative controls #569/#588 | #806 portable/nonportable comparisons and replay; stable schema review still required |
| W04.04 | partial | separate ContractIR and reference digests; explicit policy binding incomplete | #806 portable/nonportable comparisons and replay; stable schema review still required |
| W04.05 | partial | named claims, typed models and CLI; stable diagnostics and compatibility review | #806 portable/nonportable comparisons and replay; stable schema review still required |
| W05.01 | partial | historical policy data and selector; cost-based policy review | #806 three execution backends; resource and dedicated-host limits remain |
| W05.02 | partial | #582 deterministic selector and override; fixed-policy and budget accounting review | #806 three execution backends; resource and dedicated-host limits remain |
| W05.03 | partial | logical quotas and backend caps; preparation, memory and process accounting incomplete | #806 three execution backends; resource and dedicated-host limits remain |
| W05.04 | partial | historical non-Clifford recovery controls; matched policy/cost acceptance needs ledger | #806 three execution backends; resource and dedicated-host limits remain |
| W05.05 | verified | #583 finite exact phase and even controlled phase with full-column controls; arbitrary angles excluded | #806 three execution backends; resource and dedicated-host limits remain |
| W06.01 | partial | #588 portable report for Clifford only; native other families lack common envelope | #806 2,985 repeated byte mutations and 333 verdict tamper tests; new structured negatives pending |
| W06.02 | verified | #578/#585/#588 Transition/StateEigen independent replay and partial/invalid controls | #806 2,985 repeated byte mutations and 333 verdict tamper tests; new structured negatives pending |
| W06.03 | partial | native exact family controls, not all independent recomputation in unified reports | #806 2,985 repeated byte mutations and 333 verdict tamper tests; new structured negatives pending |
| W06.04 | partial | CLI status explanations; structured issue codes and source context incomplete | #806 2,985 repeated byte mutations and 333 verdict tamper tests; new structured negatives pending |
| W06.05 | partial | tamper tests and bounds; broader systematic malformed-input testing | #806 2,985 repeated byte mutations and 333 verdict tamper tests; new structured negatives pending |
| W07.01 | verified | #582 two-certificate sequential composition with signed intermediate identity and negatives | #806 execution gates; no new composition or compiler API claim |
| W07.02 | partial | #589 compute-copy-uncompute example; reusable module clean-subspace contract rules incomplete | #806 execution gates; no new composition or compiler API claim |
| W07.03 | partial | inverse rewrite evidence and resource counts; general pass interface incomplete | #806 execution gates; no new composition or compiler API claim |
| W07.04 | verified | #574 inverse cancellation with independent replay and full-column checks | #806 execution gates; no new composition or compiler API claim |
| W07.05 | partial | #583 final verification and digest binding; target mapping and native checked lifecycle not qualified | #806 execution gates; no new composition or compiler API claim |
| W08.01 | verified | #569/#583 bounded local dense/sparse execution and seeded sampling in admitted scope | #806 2,700 backend comparisons; ideal local execution only |
| W08.02 | partial | common sampling/expectation operations exist; typed protocol and errors not frozen | #806 2,700 backend comparisons; ideal local execution only |
| W08.03 | partial | #583 static Qiskit adapter roundtrip; optional execution adapter not qualified | #806 2,700 backend comparisons; ideal local execution only |
| W08.04 | verified | #585 36 static OpenQASM roundtrips and six negative cases | #806 2,700 backend comparisons; ideal local execution only |
| W08.05 | partial | #583 checked local workflow; hardware adapter interface not yet qualified | #806 2,700 backend comparisons; ideal local execution only |
| W09.01 | verified | #583 seven-command CLI and installed controls | #806 current identity/guide and installed tests; external first use pending |
| W09.02 | verified | #589 pytest examples installed; reusable downstream CI/report export template outstanding | #806 current identity/guide and installed tests; external first use pending |
| W09.03 | partial | preview guide and example README; full versioned API/migration/troubleshooting | #806 current identity/guide and installed tests; external first use pending |
| W09.04 | partial | #589 three projects validated; full 25-application migration not reconciled | #806 current identity/guide and installed tests; external first use pending |
| W09.05 | external | independent first-use without maintainer not performed | #806 current identity/guide and installed tests; external first use pending |
| W10.01 | partial | pinned MQT and Stim manifests; host affinity and all matched budgets incomplete | #805 application/parser artifacts and recomputed negative results; #100 dedicated host outstanding |
| W10.02 | partial | Stim/native overlap and historical benchmarks; MQT QCEC/QuCheck matched comparison pending | #805 application/parser artifacts and recomputed negative results; #100 dedicated host outstanding |
| W10.03 | verified | #590 30/36 distinct MQT circuits in five families; Benchpress subset pending | #805 application/parser artifacts and recomputed negative results; #100 dedicated host outstanding |
| W10.04 | external | #100 dedicated host and repeated controlled profiles; owner decision if unavailable | #805 application/parser artifacts and recomputed negative results; #100 dedicated host outstanding |
| W10.05 | partial | raw reports and prior-art research; unified public comparison and losses matrix pending | #805 application/parser artifacts and recomputed negative results; #100 dedicated host outstanding |
| W11.01 | partial | versioned read-only CLI and typed contract IDs; final schema review | #165/#462/#788 external studies/review not performed |
| W11.02 | external | #559 audit fixtures exist; independent reviewer and held-out tasks not frozen | #165/#462/#788 external studies/review not performed |
| W11.03 | external | 5 developers and 30 actual agent trials not performed | #165/#462/#788 external studies/review not performed |
| W11.04 | partial | install/example docs; pilot onboarding and migration guide incomplete | #165/#462/#788 external studies/review not performed |
| W11.05 | external | feedback and consented aggregate not collected | #165/#462/#788 external studies/review not performed |
| W12.01 | partial | local name/license and metadata; final dependency/governance/security review and owner approval | #806 package, provenance and metadata work; release not approved |
| W12.02 | partial | installed three-platform wheels; #591 one-command bundle candidate pending; SBOM/security review | #806 package, provenance and metadata work; release not approved |
| W12.03 | pending | RC freeze, exact merged tree qualification and remaining P0 gates | #806 package, provenance and metadata work; release not approved |
| W12.04 | pending | dry-run, rollback and owner-approved release; no publication authorized | #806 package, provenance and metadata work; release not approved |
| W12.05 | partial | post-V0 non-goals documented; owner decision and final release limits pending | #806 package, provenance and metadata work; release not approved |

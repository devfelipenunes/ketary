# QContract: parallel roadmap from Alpha to stable open-source SDK

Decision date: 2026-12-03 (America/Sao_Paulo). Proposed engineering plan; no release approval. Baseline main merge #820 `10db92c3ddbd23c6b233d6df3f915a2f1647e1fe`. Companion #822 product pilots passed all four Alpha qualification jobs at `975eed194727204adff3ea60babcbc9479f79e1a`; integration and main regression must be checked separately. Freeze Alpha runtime and qualify the final integrated tree before promoting Beta work. This plan extends, does not replace or waive, the existing 60-criterion [V0 roadmap](v0-roadmap.md), [acceptance ledger](v0-acceptance-ledger.md), historical register, or #35/#258 release gates.

## Product direction and constraints

QContract: open-source Python SDK for contract-first, verifiable quantum software engineering. Own immutable ProgramIR, optional Qiskit interoperability, zero mandatory dependencies for independent core, explicit optional backends. No new language/DSL, no broad API rewrite, no universal verification or performance claim. Keep ideal exact proofs, bounded estimates, numerical comparisons, hardware measurements and independent mechanized proofs distinct. Four verdicts remain fail-closed. Unsupported/unresolved must never authorize a required guarantee. Preserve exact evidence identities and prior schema semantics.

## Parallel workstreams

| ID | Priority / target | Existing starting point | Deliverable and acceptance |
|---|---|---|---|
| B01 Composition | P0 Beta | composed_evidence.py, clean_modules.py, W03/W07, #510 | Typed module contracts, explicit wire mapping and ancilla assumptions; sequential/tensor rules with stated scope, independently replayable composition and identity binding. Exhaustive small independent matrices; mismatched widths, dirty ancilla, altered evidence, phase and order negatives. |
| B02 Parameters | P0 Beta | finite_phase.py, variational.py, W03/W04/W05 | Immutable typed parameter declarations and exact finite-domain binding first; explicit binding digests, proof scope and finite-family certificate aggregation. Numerical arbitrary angles remain separate; symbolic all-domain proof only after separate soundness review. Reject missing, extra, out-of-domain, noncanonical or nonfinite values. |
| B03 Approximation | P0 Beta | approximate_bounds.py, variational.py, W04/W05/W06 | Exact rational interval/error budgets, norm and phase policy, conservative composition and bound provenance. Separate certified enclosures from float diagnostics; independent small oracle, boundary/overflow/error propagation checks. Fail closed if bound unavailable or exceeds tolerance. |
| B04 Checked compiler | P0 Beta/RC | checked_rewrite.py, W07 | Small typed pass protocol with pre/postconditions, target digest, independently replayable local rules and composition. Start cancellation and disjoint commuting gates; full-column independent controls incl. phase-sensitive negatives. Resource reductions only for matched semantics; no blanket optimization claim. |
| B05 Standard library | P0 Beta | 25 applications/157 scenarios, W03/W07/W09, #460 | Reusable Python modules with executable contracts, examples and provenance. Start Bell/GHZ, parity and clean workspace, reversible arithmetic and bounded exact QFT/QPE; gate each by admitted route. Library release requires B01 interface and B02/B03 for applicable parameterized/approximate components. |
| B06 Interoperability and backends | P1 Beta/RC | qiskit_adapter.py, W08, #821 | Stable capability/error protocol, static round trips and separate optional execution adapters. Verify lowered identity/layout and reject unsupported constructs. Simulator first; physical IBM pilot separately deferred until owner enables credentials/quota; ideal guarantees do not certify hardware. |
| B07 Scientific assurance | P0 RC | Lean feasibility, W03/W06/W10, #788 | Specify soundness obligations, trust base, independent checker and reviewed scoped theorem statements. Prove narrow core rules before broader claims. Optional Lean research only; no new mandatory runtime or unsupported novelty claims. |
| B08 Developer experience and public API | P0 Beta | first-use guide, W01/W09/W11, #165/#462 | Single idiomatic Python workflow, stable allowlist/type hints, errors, docs/examples, downstream CI template. Real five-developer and 30-agent matched pilot with consent, independent rubric, failures and denominators; no synthetic user results. |
| B09 Security, performance and reliability | P0 RC | #100/#788, W05/W06/W10/W12 | Reuse malformed evidence, resource limits and negative controls; independent review, dependency/provenance/notice checks; controlled host matched workloads and RSS, raw samples, all losses. No shared CI substitution; release blocker decisions explicit. |
| B10 Open-source governance/distribution | P0 Alpha/Beta/RC | W01/W12, #35/#258 | License/NOTICE review, CONTRIBUTING, SECURITY, issue templates, versioned docs, support/compatibility and RFC/deprecation policy, maintainer ownership; reproducible wheels and install/rollback rehearsal. Public registry identity, tags and releases require explicit separate approval. |
| B11 Integration and traceability | P0 all stages | #258, W01/W12 | One ledger with exact head, acceptance, linked evidence and dependencies; combined installed-wheel CI, rollback and main tree parity; do not count scope routing as completion. |

## Initial work in parallel (Wave 1)

All six packages can be researched and designed concurrently without modifying Alpha. Use separate branches from the confirmed integrated baseline. Each package submits its specification, reference oracle, negative test plan and small prototype only where justified. Shared interfaces owned by B01/B02/B03 with B11 arbitration; no concurrent edits to the same core schema.

- R1 B01: formalize one reusable Clifford module and composition proof, compare direct vs composed evidence; include clean workspace and signed boundary controls. Existing #510 research is numerical for CPTP effects; do not present as exact proof or promote it automatically.
- R2 B02: freeze finite-domain binding semantics and implement a bounded parameter-family experiment, with independently enumerated references; no arbitrary symbolic solver.
- R3 B03: document error norm and interval rules and validate rational bound arithmetic by exhaustive small cases; distinguish actual bound certificates from numerical approximations.
- R4 B04: define pass contract and prototype a disjoint-commutation rewrite checker, without changing default compiler; bind source/target identity and verify independent gate semantics.
- R5 B05/B08: inventory library modules from existing qualified workloads, choose two introductory end-to-end examples with contract intent and negative controls; draft stable API and documentation from observed friction, not speculative new abstractions.
- R6 B07/B09/B10: audit trust assumptions and existing governance files, prepare review checklist and scoped performance protocol, reuse #788/#100/#35; no claims of external approval.
- B06 static interoperability can proceed alongside R1–R6 on the existing subset; physical QPU remains deferred. B11 integrates only reviewed nonoverlapping evidence and records blockers.

## Dependency and promotion sequence

Wave 1 specifications/prototypes in parallel -> shared interface review (B01/02/03/04) -> Wave 2 implementation and cross-lane regression (B05 depends on applicable contracts; B06 depends on checked lowering for execution; B08 follows actual API) -> Beta integration -> Wave 3 external validation and RC audit -> stable API and V1.0 decision. Governance/docs, controlled-host readiness and independent review preparation run concurrently throughout. Do not merge overlapping experimental PRs or change public schemas until semantics and migration decisions reviewed. PRs must pass exact-head CI, independent or analytic oracle, negative controls, installed CPython 3.12 matrix where applicable, traceability, scoped limitations and no downgrade of Alpha invariants.

## Milestones and exit gates

| Stage | Gate |
|---|---|
| Alpha closure | #820 integrated, #822 integration and main regression confirmed; core wheel identity, existing acceptance ledger preserved. Internal artifact is not a public release. |
| Beta | B01–B05 admitted bounded interfaces and examples qualified; B06 static profile and B08 documented workflow; B10 contributor/security documentation and reviewed scope. No experimental research automatically becomes public API. |
| RC | Verified compilation/lowering, explicit backend limits, final mathematical/security/provenance review, reproducible distribution, external usability and controlled-host evidence or only explicitly approved permitted deferrals. Hardware claims require hardware evidence; hardware support is not a pretext to bypass ideal guarantees. |
| V1.0 | Stable documented supported scope, versioned compatibility/deprecation policy, complete applicable release gates, maintained documentation/CI/governance and explicit owner publication authorization. Not Qiskit feature parity. |

## Measurement and reporting

For each deliverable: status (planned / prototype / qualified / integrated / external-blocked), exact commit, tests, admitted domain, independent reference, counterexamples, performance raw data if applicable, and next action. Measure correct acceptance/rejection, unsupported and inconclusive, certificate replay and mutation detection; distinguish verification, compilation, execution and queue time. Compare only matched workloads and semantics. Do not infer productivity from authored tests. No artificial issue closure or calendar promises.

Canonical coordination: #258 for integration, #35 distribution, #510 research composition, #460 library/application corpus, #507 comparative benchmark, #100 controlled CPU, #165/#462 developer and agent study, #788 independent review, #821 deferred QPU. Map tasks to existing W criteria; create child issues only for genuinely distinct deliverables after checking history. The roadmap itself does not complete any implementation.

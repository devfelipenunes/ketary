# Alpha closure handoff: engineering, product and distribution

Evidence review: 2026-12-03 (America/Sao_Paulo). This document is a handoff, not an independent review, release approval or a runtime change. Parent PR #820, audited head `3f66a537d2df43324a2535afa8b27f98d696eb84`, frozen runtime `006e87629329bcc8b3608a7445e5ffb230ca1e9e`, main baseline `73b6d2f38a6e743619a7c79f41ef3c7d13b97988`.

## Engineering decision record

- All 18 reported pull-request workflows on audited head succeeded. Alpha run [47251500703](https://github.com/devfelipenunes/ketary/actions/runs/47251500703) has 4/4 successful jobs (Ubuntu 22.04, Windows latest, macOS 15 and matrix evidence). Each OS job completed the clean offline core-only first-use step on the supported matrix; the matrix job audited exact-commit archives, pure wheel identity, release metadata and P02 candidate bundle.
- This resolves the 3.12 CI first-use reproduction gate; internal security controls are not an external security audit.
- PR remains mergeable according to GitHub but has no submitted reviews. Branch protection read previously returned 403. Do not bypass any required checks, and do not merge overlapping predecessor PRs.
- Integration: obtain required review and confirmation of applicable branch rules; verify unchanged audited head and main baseline; integrate #820 only with expected head SHA. Record resulting main SHA and trigger normal main CI. Require all expected workflows and installed matrix, wheel digest, scope, negative controls and replay parity. If any gate fails, hold distribution, diagnose on separate branch and use a reviewed revert if needed; do not force-push main.
- Controlled performance #100: the previously authorized connected host is offline at this review. Do not substitute a shared runner. Run existing `research/qcontract_v0/replicate_alpha_lifecycle.py` on one authorized idle host, separate fresh installed frozen/candidate environments, identical Python and workload; archive hardware/OS/CPU affinity/load/power information, versions, raw interleaved timings, RSS, sample count and dispersion. Report cold preparation, verify, evidence production/replay, warm reuse and end-to-end separately. Match work, output and verdicts; report unfavorable cells, not just speedups. No QPU work (#821).

## Product validation

Reuse existing suites, not duplicate application counts. The prior integrated portfolio documents 25 distinct application intents, 157 primary scenarios, all ten admitted families in the relevant qualified profiles. The exact-head CI completed practical application portfolio, bounded algorithms, independent ProgramIR preparation and scaling/diagnostic steps. These are authored tests, not external user outcomes. Optional native capability is not a guarantee of the independent wheel.

| Workload | Existing evidence / proposed next task | Scope and oracle |
|---|---|---|
| Option pricing | Proposed held-out bounded payoff/expectation task; no new implementation or result claimed | Synthetic prices, classical enumerated expectation; verify only admitted circuit subclaims; no general amplitude-estimation or pricing guarantee |
| Portfolio optimization | Existing `experiments/sdk_financial_portfolio_application.py` research pilot; qualify as separate paired task before general claim | Synthetic mean-variance, enumerate feasible optimum, finite angle QAOA, compare Qiskit statevector; parity primitive exact, full algorithm not proved |
| Molecular | Existing `docs/qcontract/h2-application-pilot.md` and H2 research | Small fixed Hamiltonian exact diagonalization and numerical Qiskit reference; arbitrary rotations/optimizer outside exact proof domain |
| Quantum ML | Proposed held-out small synthetic classification/feature circuit | Fixed train/test split, matched circuits and classical baseline; check admitted feature/transition subclaims; no accuracy or quantum advantage claim |
| Error correction | Existing `docs/qcontract/applications/finite_error_audit.py` and algorithm suite | Declared finite error set, independent code criterion; no physical fault-tolerant correction claim |

Before collecting data, independent reviewer approves tasks, held-out variants, exact wheel identities, scoring and task digests (#462). For each matched workload use equal requirement, gate scope, tools and budget, independent oracle, correct/defective/allowed-rewrite variants, report correct acceptance/rejection, unresolved/unsupported, diagnostic usability, actual time and authored LOC by category (exclude imports/boilerplate consistently), and raw phase-separated classical timing. Separate Qiskit-only from contract-first; a numerical pass is not equivalent to exact replay. No causal productivity claim without real study. Five real external developers and 30 actual agent trials follow existing #165/#462 protocol. No participant outcomes yet.

## Distribution decision

Internal core distribution: `qcontract-p02-core-local` 0.1.0a0, import `qcontract`, CPython 3.12, zero mandatory dependencies. Do not rename or upload. Expected frozen wheel SHA-256 `1295b9465324816e3130cc95ec43dbbc24b893eccad6a34cb8fbdfa157f15dcb` per #820 and first-use guide. Exact new run archives are available:
- Linux core candidate artifact 15802861046
- Windows core candidate artifact 15802111454
- macOS core candidate artifact 15802371909
- Matrix evidence artifact 15802661474

Use the [first-use guide](alpha-performance-first-use.md) and exact verified wheel only. CI matrix metadata rehearsal passed; no independent re-download or byte-level audit by this handoff author claimed. Before distribution: integrated main evidence; reviewed API/scope and 60-criterion ledger; license/NOTICE and component provenance; dependency/advisory scope and remaining findings; public name/version availability; checksums and provenance/signing decision; local install/rollback rehearsal, independent review, external and controlled-host gates or explicit documented permitted owner deferral. Keep native/Lean separate. No registry reservation, tag, release or public upload without separate explicit authorization (#35).

## Remaining gates

| Gate | Status |
|---|---|
| A01 exact-head CI evidence review | complete, internal |
| A02 controlled integration | awaiting review/branch rule verification |
| A03 main regression | not run; depends on A02 |
| A04 controlled CPU | blocked: host offline |
| A05 product application evidence | existing suites qualified; held-out applications and matched independent tests outstanding |
| A06 security | internal checks passed; independent review outstanding |
| A07 documentation | first-use guide exists, this candidate handoff prepared; independent editorial/public-scope review outstanding |
| A08 distribution | internal artifacts and rehearsal passed; publication gates open |
| A09 external developer/agent evaluation | protocol exists; approval, recruitment and actual trials outstanding |
| A10 IBM QPU | deferred by owner; #821 separate |

No additional engine feature, performance guarantee, external audit claim or public release.

## Final main checkpoint — 2026-12-07

This supersedes the pre-merge statuses above; the historical checkpoint is retained. No new functionality or release authorization.

- Main `6b1974428dfe16a688cc5d56155944329754b298`: final Alpha workflow [47889453616](https://github.com/devfelipenunes/ketary/actions/runs/47889453616), 7/7 jobs passed, including three installed-wheel jobs, three local-profile recovery jobs and matrix evidence. Matrix artifact 16089989434 reports passed with no errors.
- Independently fetched three P02 ZIPs (Linux 16091471603, Windows 16090957459, macOS 16092211632); archive SHA-256 matched GitHub metadata, ZIP CRC and all 285 RECORD rows across nine wheels passed. Every candidate manifest identifies the same main commit. Core SHA-256 is 1295b9465324816e3130cc95ec43dbbc24b893eccad6a34cb8fbdfa157f15dcb on all platforms, unchanged from the frozen #820 wheel. Python 3.13.5 actual offline pip dry-run rejected it as unsupported. Core METADATA declares Apache-2.0, includes LICENSE and has no mandatory dependencies; license rights and publisher approval remain separate.
- OSV logs on the three installed-wheel jobs report no known advisories in the queried scope and zero unknown-not-queried components. This is not a security certification. Optional component notices and target-linked SBOM are not cleared for redistribution; keep optional native bundle separate.
- #855 local distribution/first-use preparation and #787 provenance/replay policy closed on evidence. No independent participant outcomes or signed publisher identity are asserted.
- #786: existing exact byte accounting, early checkpoint shape rejection, reference admission and fail-closed execution controls are in the canonical installed tests. The additional bounded Linux subprocess replay diagnostic in test_sdk_resource_preflight.py requires exact-head CI before final disposition. It does not turn in-process replay into a sandbox or promise hard RSS bounds.
- #842: the current-profile page governs the recommended wheel and supported Python; README, developer guide, onboarding and preview point to it. Existing examples and documentation CI must remain green.
- #258: the historical 60-criterion crosswalk (14 verified, 39 partial, 2 pending, 5 external) remains intact. Exact main integration and local packaging gates now have direct evidence. A scoped local Alpha acceptance is not blanket completion of all historical product clauses. New functionality (extended non-Clifford, contract quality, effect contracts, performance redesign, expanded atlas) is proposed for Beta, not verified or silently removed.
- #35 remains the final release decision: review required-check configuration (previously unreadable), rights/notices, exact artifact, identity, external review and controlled-host gates or explicit permitted deferrals, and separate owner authorization. The internal Alpha is qualified; public distribution is not authorized.

## Closure checkpoint after #861

Integrated main `afe3a2fe88b439ae458e2add418b910f157f20e0`: exact candidate 13/13 jobs and post-merge Alpha run [47897361341](https://github.com/devfelipenunes/ketary/actions/runs/47897361341) 7/7 successful. Core/native package paths unchanged from frozen #820. #786 closed on direct Linux JUnit evidence from artifact 16090524680: pre-hash preparation cap, byte boundary and checkpoint shape tests passed; 64 claims × 514 gates, 5,203-byte evidence, peak process RSS 81,044 KiB, measured region 0.010728167 seconds, process CPU 0.04514 seconds, trusted child with 15-second CPU/256 MiB address-space caps and 20-second parent timeout. Shared-runner diagnostic, not a general resource or performance guarantee. Independent security review remains #788.

Manual offline audit: 33 local documentation link destinations exist at this integrated tree. The existing installed documentation check is extended to enforce local link and version consistency automatically. External URLs and anchor semantics are not verified by the offline check. Exact-head CI is required for this final documentation maintenance change. #258 closure is limited to the integrated engineering checkpoint; historical acceptance and external/publication gates remain governed by #35, #788, #100 and #165/#462.

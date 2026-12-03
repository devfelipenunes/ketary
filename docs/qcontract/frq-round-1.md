# Final Release Qualification — round 1

Baseline main: `9f932f7678768d45d1a8ac40be6679a869955395`. #805 17/17 pre-merge workflows; post-merge run [47109709145](https://github.com/devfelipenunes/ketary/actions/runs/47109709145) 4/4. Internal engineering inspection, not independent human review. No runtime changes, no release/tag/registry upload. Release remains blocked until required gates and critical findings are resolved.

## Direct inspection

Downloaded all seven post-merge artifact ZIPs: API SHA-256 and ZIP CRC matched 7/7. Six bundle manifests name the exact main commit; verified their listed wheel SHA-256 values. Independently checked every wheel member against RECORD (hash/size/path uniqueness; RECORD self row exempt): 27 wheel copies, 837 RECORD rows, 5 unique hashes. Core and Python native facade each byte-identical across all nine copies; native binaries are platform-specific. Core metadata: qcontract-p02-core-local 0.1.0a0, CPython 3.12, Apache-2.0, no mandatory runtime dependencies. Interop extra pins Qiskit/QASM importer. Core license present; native extension includes third-party notices.

Core hash: `d1a439909285da53cc5906c558e45f711847b1eff04eba5b0cd548f5ab33c1ab`.
Native facade hash: `443588561a9354fb445de71781a10957f75cbb839f968db1f783f7d35c08fa84`.

OSV reports: 16 core/locked-Cargo and 11 optional queries per OS, 81 query rows total (not unique dependencies); 0 recorded advisory IDs. This is a dated CI snapshot, not a fresh independent scan, exploitability review, SBOM or legal clearance. Optional antlr4-python3-runtime and scipy report no declared license files; verify distribution obligations, and do not redistribute third-party dependencies unnecessarily.

### Runtime diagnostic

Extracted the verified pure core wheel and ran a new seeded independent NumPy matrix oracle under available Python 3.13.5 (unsupported by package metadata; diagnostic only). 300 circuits, widths 1–4, 900 execution comparisons (300 per backend), maximum amplitude discrepancy 7.11e-16; 1200 contract row decisions (242 PASS, 462 FAIL, 496 UNSUPPORTED), no incorrect definitive verdict against oracle; 300 replays, 111 explicit verdict tamper tests, 600 execution-gate checks, 995 changed-byte report mutations, zero observed errors. Unsupported results not counted as correctness successes. Fuzz limited to one Bell report. 37 Python modules parsed; one reciprocal import pair (authoring_pilot/contracts; local import may be intentional). New workflow repeats matrix test in Python 3.12 on three OS using a freshly built wheel, pinned numeric oracle, raw rows and wheel hash; no results yet at report creation.

Source inspection of SDKSession/BoundContract: verified execution calls verify then require then execute with digest check; portable replay checks schema, canonical serialization, exact input identities and independent recomputation. Resource caps logical, not physical process isolation. This does not establish full proof or adversarial security.

### Scientific review

Downloaded all ten deep application/DX ZIPs from [47108667465](https://github.com/devfelipenunes/ketary/actions/runs/47108667465) plus parser ZIP from [47108667069](https://github.com/devfelipenunes/ketary/actions/runs/47108667069). API hashes and CRC match; application row counts 187 total (177 application rows and 10 DX rows, some rows aggregate trials). Commit recorded is pre-merge head 6f3984e7ccdd49322783637f3468f7764f0711af; experiment wheel digests differ by job and from main wheel, so no binary identity claim. Selected raw result reconciliation:
- A01: 1,134 cases; 252 restored, 882 rejected, including clear syndrome but logical failure. Not fault-tolerant hardware.
- A02: 96 rows, accepted/equivalent agrees in all 96.
- A03: four molecular rows; deeper ansatz did not improve incumbent gap.
- A04: four controls, correct/global phase accepted, dirty ancilla/phase rejected.
- A05: five held-out synthetic splits, mean accuracy quantum .45, linear .48125, RBF .91875, polynomial .89375.
- A06: QAOA mean best beats uniform in 6/9, greedy in 6/9; not universal advantage.
- A07: 47/384 quantum optimum trials versus 227/384 uniform feasible; no commercial advantage.
- A08: 18 stress rows, descriptive synthetic risk only.
- A09: 27 rows; maximum absolute parity error 1.20e-12.
- DX: 10 authored rows, not human productivity.
- Parser: recomputed medians from all 48 subprocess records; same evidence SHA/verdicts across modes per fixture. At width 1024, scalar/table ratio 32.77x without checkpoints and 21.88x with checkpoints on shared CI. Dedicated host not qualified.

## Findings and gate dispositions

| ID | Severity | Observation | Required disposition |
|---|---|---|---|
| FRQ-F01 | High | All three outer alpha archive SHA-256 values reported by matrix differ from GitHub API downloaded ZIP hashes; inner wheel hashes and manifests verified | Explain archive representation/repacking or investigate provenance, document both digest layers, rerun evidence audit if unexplained (#787). Do not call it proven corruption. |
| FRQ-F02 | High | Historical local release identity and closure docs list retired distribution/import/CLI names; current core metadata differs | Reconcile active onboarding, identity and security/release documentation with actual supported package; historical records explicitly labeled (#35). |
| FRQ-F03 | High | Independent math/security review not performed | Obtain independent human reviewer with findings and dispositions (#788); no same-agent substitute. |
| FRQ-F04 | Medium | Optional metadata has two missing declared license file lists; scoped inventory not target-linked SBOM | Review actual notices and obligations; core-only distribution recommended pending native/optional clearance. |
| FRQ-F05 | Medium | Scientific job wheels have different hashes from each other and main release wheel | Compare source/content/RECORD or rerun on exact audited release wheel, preserve negative results (#258/#507). |
| FRQ-F06 | Medium | Existing 60-item ledger historical (42 partial, 3 pending, 10 verified, 5 external) | Reconcile criterion-by-criterion; distinguish Alpha scope from future features without silently waiving requirements (#258). |
| FRQ-F07 | Medium | Local runtime diagnostic uses unsupported Python 3.13 | Repeat on Python 3.12 in FRQ workflow and preserve exact-head artifacts. |
| FRQ-F08 | Medium | Dedicated CPU replication and real external usability studies pending | Existing #100/#165/#462; owner-approved deferral only where policy permits. |

## Audit fronts

| Front | Round 1 status | Remaining |
|---|---|---|
| AUD01 architecture | partial: module inventory, critical lifecycle source | full dependency graph/canonical source and dead-code review |
| AUD02 math | partial: independent finite matrix diagnostic | 3.12 matrix and independent expert review |
| AUD03 execution | partial: 900 comparisons | larger widths/resource boundaries, official interpreter |
| AUD04 contracts | partial: rows, replay/gate and source | additional profiles, exhaustive critical-path review |
| AUD05 security | partial: mutation checks and trust boundary | broader fuzz, resource isolation, dependency/security review |
| AUD06 tests | partial: seeded negative controls | mutation score, branch coverage and historical gate crosswalk |
| AUD07 performance | partial: raw parser medians | dedicated host or eligible explicit deferral |
| AUD08 developer | partial: CI DX rows only | external users/actual matched agent trials |
| AUD09 API | partial: 12 root exports, frozen CI parity | full public scope, deprecation/compatibility audit |
| AUD10 docs | finding F02 | execute updated guides and identity reconciliation |
| AUD11 applications | partial: raw results inspected | exact release wheel reproducibility |
| AUD12 comparisons | partial: scoped comparisons reviewed | matched budgets/negative outcomes and broader reproduction |
| AUD13 supply chain | partial: metadata/OSV/notice inventory inspected | F04, current advisory/provenance review |
| AUD14 packaging | integrity subgate passed 7 ZIP / 27 wheels | F01, install evidence, publication dry run and rollback |
| AUD15 repo/CI | partial: 17+4 checks, existing issues mapped | 60 acceptance criteria and historical retirement reconciliation |
| AUD16 independent | blocked external | F03 and formal go/no-go |

Re-use issues #35, #258, #787, #788, #100, #165, #462, #507. No new feature work. Do not tag or publish based on this round alone.

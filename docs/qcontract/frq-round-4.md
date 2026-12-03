# FRQ R04 — distribution and targeted mutation closure

Baseline main 9f932f7678768d45d1a8ac40be6679a869955395. Exact R03 head 4a4734e5db7a8e7eccf91a47610d2b627f17f62d: 7/7 workflows successful. R04 adds only audit code/workflow/documentation, not SDK runtime features.

## Verified R03 artifacts
Run [47123935311](https://github.com/devfelipenunes/ketary/actions/runs/47123935311). Downloaded artifacts 15732175414, 15732110182, 15730158500; API ZIP SHA-256 and CRC matched 3/3. Each embedded wheel matches qualified core SHA-256 d1a439909285da53cc5906c558e45f711847b1eff04eba5b0cd548f5ab33c1ab. Each platform detected all ten targeted source mutants, total 30/30 repeated probes, no survivors or error classifications. Runtime counts remain 3600 verdicts, 2112 definitive, 1488 unsupported, zero observed oracle mismatches; 2700 execution comparisons and 4014 security controls across OS. Same seed, not independent draws.

## Architecture and license inspection
Actual core wheel: 44 files, 37 Python modules, one py.typed, six distribution metadata/license files. AST graph: 129 explicit module relationships plus three from-package imports, 132 edges total. Single reciprocal strongly connected component authoring_pilot/contracts; the reverse import occurs within methods, not a module initialization cycle. No basis to delete experimental submodules merely because not reachable from __init__. One direct subprocess.run call in isolated_verify, fixed module worker and timeout; not a sandbox. Optional imports include NumPy, Qiskit and private native facade, no mandatory runtime dependencies. Static scan not an exhaustive security proof.

Queried exact main Git tree, independently recomputed Git blob hashes of all 38 shipped source/typing files: 38/38 exact, no extra source files. Root and package LICENSE Git blob 20e4bd85661f5fbc86e0a8aac3934ddabe776160 also matches wheel bytes; SHA-256 c1b9df1275e769f3dbab000d1e457a2d4b0f28eb5da6c77e48dc37eeba202ed7. METADATA Apache-2.0, Python >=3.12,<3.13; qcontract-p02-core-local 0.1.0a0, py3-none-any; only two optional interop requirements; no third-party binary shipped in core. Technical license/inventory check only, not legal review of source contributions or optional dependencies. New core distribution gate checks exact Git bytes, RECORD, paths, metadata, license, AST import inventory and file SHA-256; CI pending.

## Extended mutation probes
Ten additional targeted source defects detected in temporary extracted wheel copies locally (Python 3.13.5, diagnostic only): duplicate JSON keys, aliased wires, width mismatch, dense budget, sparse work and support caps, compact checkpoint content, specialized recomputation, specialized replay budget, isolated worker identity. All ten baseline probes passed and all ten mutant probes failed by assertion; no crash-only detections. Existing harness extended to 20 distinct mutations; supported OS/Python matrix awaits new head CI. No global mutation score.

## Proposed release-specific go/no-go (not an amendment of historical criteria)
| Gate | Required for experimental core-only GitHub prerelease | State |
|---|---|---|
| G01 | Immutable main and exact integrated CI; preserve rollback reference | previous main qualified; R04 branch not merged |
| G02 | Correct admitted ideal mathematical profiles, negative controls and independent reviewer disposition | automated evidence present; independent review blocking #788 |
| G03 | Fail-closed verification/replay and explicit logical/physical resource limits | scoped tests pass; expanded tests pending |
| G04 | Frozen installed API, CLI, version, guide, scope and limitations | prior CI passed; final head pending |
| G05 | Exact core source/wheel/RECORD/metadata and all OS installation | 38/38 source parity; new CI gate pending |
| G06 | Core distribution provenance and license/notice/advisory review | bytes/license checked; final review and fresh scoped reports pending |
| G07 | Reproduce science with exact wheel, retain losses/unsupported results | R03 scoped evidence passed; final head confirmation |
| G08 | Rehearsal, rollback and checksums; no unsupported publication claims | prior local rehearsal passed; final head pending |
| G09 | Explicit owner disposition of remaining historical scope and eligible external deferrals | not approved; 14 verified/39 partial/2 pending/5 external unchanged |
| G10 | Independent reviewer sign-off and owner approval of exact release payload | blocked, no tag or upload |

Proposed scope: core-only wheel v0.1.0a0, source archive, SHA256SUMS, license, installed documentation, release notes and exact CI/commit links. No native bundle, PyPI, hardware/production claim, stable compatibility promise, or general performance superiority. Optional native and interop license/target-linked SBOM work remains open, not cleared by excluding binaries from release. No public package name reservation. Signing/attestation not implemented; hashes are not publisher authentication. Dedicated host and independent developer/agent studies may only be deferred by explicit owner decision where allowed; independent mathematical/security review is not waived. Historical 60 criteria remain intact, no invented acceptance percentage. See #35 #258 #787 #788 #100 #165 #462 #507.

Recommended next action: qualify this audit-only PR then merge only if all checks pass and source tree remains identical. Freeze actual post-merge artifact, stop adding audit experiments unless a concrete failing gate requires it. External reviewer and explicit owner scope decision remain required before release.

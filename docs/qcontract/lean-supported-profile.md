# Independent Lean verifier — supported-profile promotion gate

Status: internally qualified, integrated Linux candidate; independent review and public distribution clearance remain pending (2026-12-10).

## Target contract and scope

Promote a separate, opt-in Linux x86-64 verifier first, not the entire Lean research tree and not the default Python engine. The target is the exact ideal signed-Pauli Clifford Transition profile, 1–1024 wires, at most 4096 gates, canonical ASCII JSON and bounded inputs/work. Other domains, StateEigen, structured-T, arbitrary non-Clifford, hardware behavior and arbitrary JSON remain outside this promotion. No mandatory Lean dependency in the Python SDK.

The producer, trusted expected program and claim, and independent checker must remain separate. A valid FAIL is a mathematical refutation, not a corrupted certificate. A hash binds bytes but is not a publisher signature.

## Exact baseline

- Archived research PR #807, head 230b892b4ea757086b27a3769e4bcd1a39d1a466, closed without merge; five historical workflows succeeded, including [consolidation](https://github.com/devfelipenunes/ketary/actions/runs/47180615579). Do not infer current compatibility.
- Current independent optimized local Alpha: 0.1.0a0+quality.unified.1, SHA-256 0804fe690587a3bbd13c506bc251202a8ce4677ca2f90e6ed7e81df8f6f05a26.
- New requalification workflow builds the pinned historical checker and current exact wheel, runs 390 GHZ and 144 boundary requests plus isolated install. These are repeat controls, not new independent research. The original current-wheel requalification passed (run 48527757300), including 534 corpus cases, two isolated installation checks and six real CLI checks. The inventory-fixed rerun also passed (48562967812). The hardened candidate f1d2b57a44608f4a9746d3b3e3a186548a3a5a06 passed all eight workflows; Lean run [48565272634](https://github.com/devfelipenunes/ketary/actions/runs/48565272634) passed both jobs. PR #878 integrated at 7655f8a656ef8f7a6dfdf792ede15a0468b3b8e5. This is internal qualification, not independent approval.

## Candidate acceptance interface

Use the explicitly selected, trusted and digest-verified native binary with `python -I research/qcontract_v0/lean_acceptance_cli.py --binary /path/to/checker program.json claim.json certificate.json`. The candidate accepts only exact protocol records; no fallback. The hardened candidate uses nonblocking Linux pipes, a single deadline, a 64-byte stdout cap, rejection of any stderr, exact cardinality and process-group cleanup on incomplete exchanges. It is not a sandbox for an untrusted executable; input reads and executable provenance remain caller trust assumptions. The previous launcher returns zero for non-acceptance and must not be used as a CI acceptance gate. Six real current-wheel controls and seven fault-injected subprocess controls are required on this head. Synthetic controls are not mathematical proof evidence.

## Exit gates

| Gate | Acceptance | Status |
| --- | --- | --- |
| L1 Compatibility | Rebuild pinned checker and current exact wheel; all prior GHZ, singleton, malformed, mutation and budget cases; isolated consumer | Passed on integrated PR #878 candidate |
| L2 Mathematical boundary | Exact theorem inventory and allowed axioms; audit composed matrix semantics, masks, singleton, PASS/FAIL; specify TCB including parser, SHA-256, compiler and caller | 23 named reports audited (2 verdict and 21 composed/mask/single-wire); independent statement review pending |
| L3 Stable interface | Versioned input and report format, strict exit codes (0 only valid PASS; 1 valid FAIL; 2 invalid/exhausted/unavailable), strict cardinality, resource bounds, timeout/cleanup, no implicit fallback | 6 real and 7 synthetic protocol controls passed; independent review and compatibility policy pending |
| L4 Distribution | Reproducible isolated Linux artifact, manifest and binary/source hashes, documented prerequisites and rollback, licensing and security checks | Isolated install and 4 package hashes passed; repeat archive gate submitted; redistribution review pending |
| L5 Independent qualification | Named independent reviewer (#788), held-out cases, review findings and retest; no critical/high unresolved findings | External blocker |
| L6 Support decision | Exact-head and integrated CI, maintained support matrix and docs, explicit owner acceptance of bounded scope; no registry release by implication | #878 integrated; main push and owner/reviewer gates remain |

Windows/macOS and general-domain support are separate extensions, not required for the first narrow Linux profile. Keep #35 and #258 governance. Do not close #788 by self-review, or declare production correctness. The first workflow is an engineering step; it does not itself satisfy L2–L6.

## Operational acceptance and rollback

- Only run a checker from the reviewed exact build, and verify its expected SHA-256 from an independently trusted manifest before execution. The CI package is an internal qualification artifact, not an approved distributable. The project license alone is not an audit of linked Lean runtime or redistribution rights.
- Required inputs are separate program, expected claim and certificate bytes; never trust the certificate to choose the intended claim. Canonical ASCII JSON and explicit schema checks are mandatory. Keep the caller, operating system, Lean compiler/runtime and Python SHA-256/launcher in the trusted computing base. No claim that generic JSON or the entire compiled binary is formally proved.
- Exit 0 is only valid PASS; exit 1 is valid mathematical FAIL; exit 2 is rejected, exhausted or unavailable. CI treats all nonzero codes as non-acceptance. No execution fallback. Keep previous Alpha wheel and original certificate replay available; an independent-checker failure cannot be overridden by an SDK PASS when independent evidence is required.
- Use the existing #788 independent review gate: exact source, named theorem inventory and axioms, independent held-out cases (not public fixtures), adversarial inputs, independent reproduction, provenance and severe-findings remediation. No reviewer approval is implied by CI.

See [product strategy](verification-first-positioning.md), [canonical Alpha profile](current-profile.md), [optional profiles](quality-optional-profiles.md), and [evidence boundary](sdk-evidence-provenance.md).

## Qualified internal artifact

Run 48565272634, artifact 16414892514, archive digest sha256:88e7b2296aa115c6881baab767698d6eddcd3409e9b22ca0c1b61854ddaf0235. Native checker 78,803,184 bytes, SHA-256 bc76babf1e9faa005fff0914b505747a53c217ccff9f7ec39888b13cb7e03a73. Same checker digest was recorded in multiple qualifying runs. The next CI gate verifies this expected binary hash and all package member hashes, emits a versioned provenance manifest, and compares two deterministic archive constructions from identical inputs. This is not proof of reproducibility across arbitrary environments. Artifacts may expire; do not replace their identities silently.

Internal package only: independent review, exact linked runtime licensing and notices, distribution provenance and public release approval remain open. The project license alone does not establish redistribution rights.

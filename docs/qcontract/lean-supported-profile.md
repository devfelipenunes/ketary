# Independent Lean verifier — supported-profile promotion gate

Status: maintained, internally qualified Linux v1 candidate (#881 merged and main CI passed); independent review and public distribution clearance remain pending (2026-12-10).

## Target contract and scope

Promote a separate, opt-in Linux x86-64 verifier first, not the entire Lean research tree and not the default Python engine. The target is the exact ideal signed-Pauli Clifford Transition profile, 1–1024 wires, at most 4096 gates, canonical ASCII JSON and bounded inputs/work. Other domains, StateEigen, structured-T, arbitrary non-Clifford, hardware behavior and arbitrary JSON remain outside this promotion. No mandatory Lean dependency in the Python SDK.

The producer, trusted expected program and claim, and independent checker must remain separate. A valid FAIL is a mathematical refutation, not a corrupted certificate. A hash binds bytes but is not a publisher signature.

## Exact baseline

- Archived research PR #807, head 230b892b4ea757086b27a3769e4bcd1a39d1a466, closed without merge; five historical workflows succeeded, including [consolidation](https://github.com/devfelipenunes/ketary/actions/runs/47180615579). Do not infer current compatibility.
- Current independent optimized local Alpha: 0.1.0a0+quality.unified.1, SHA-256 0804fe690587a3bbd13c506bc251202a8ce4677ca2f90e6ed7e81df8f6f05a26.
- New requalification workflow builds the pinned historical checker and current exact wheel, runs 390 GHZ and 144 boundary requests plus isolated install. These are repeat controls, not new independent research. The original current-wheel requalification passed (run 48527757300), including 534 corpus cases, two isolated installation checks and six real CLI checks. The inventory-fixed rerun also passed (48562967812). The hardened candidate f1d2b57a44608f4a9746d3b3e3a186548a3a5a06 passed all eight workflows; Lean run [48565272634](https://github.com/devfelipenunes/ketary/actions/runs/48565272634) passed both jobs. PR #878 integrated at 7655f8a656ef8f7a6dfdf792ede15a0468b3b8e5. This is internal qualification, not independent approval.

## Candidate acceptance interface

Use the explicitly selected, trusted and digest-verified native binary with `python -I research/qcontract_v0/lean_acceptance_cli.py --binary /path/to/checker --expected-binary-sha256 EXPECTED_SHA256 program.json claim.json certificate.json`. The candidate accepts only exact protocol records; no fallback. The hardened candidate uses nonblocking Linux pipes, a single deadline, a 64-byte stdout cap, rejection of any stderr, exact cardinality and process-group cleanup on incomplete exchanges. It is not a sandbox for an untrusted executable; input reads and executable provenance remain caller trust assumptions. The previous launcher returns zero for non-acceptance and must not be used as a CI acceptance gate. The versioned candidate requires six previous real controls, version and digest mismatch controls, and seven fault-injected subprocess controls. Synthetic controls are not mathematical proof evidence.

## Exit gates

| Gate | Acceptance | Status |
| --- | --- | --- |
| L1 Compatibility | Rebuild pinned checker and current exact wheel; all prior GHZ, singleton, malformed, mutation and budget cases; isolated consumer | Passed on integrated #881 and main |
| L2 Mathematical boundary | Exact theorem inventory and allowed axioms; audit composed matrix semantics, masks, singleton, PASS/FAIL; specify TCB including parser, SHA-256, compiler and caller | 23 named reports audited (2 verdict and 21 composed/mask/single-wire); independent statement review pending |
| L3 Stable interface | Versioned input and report format, strict exit codes (0 only valid PASS; 1 valid FAIL; 2 invalid/exhausted/unavailable), strict cardinality, resource bounds, timeout/cleanup, no implicit fallback | 8 interface/acceptance and 7 synthetic protocol controls passed; v1 compatibility policy defined |
| L4 Distribution | Reproducible isolated Linux artifact, manifest and binary/source hashes, documented prerequisites and rollback, licensing and security checks | Maintained-source package and deterministic archive passed (#881); exact linked-component redistribution review pending |
| L5 Independent qualification | Named independent reviewer (#788), held-out cases, review findings and retest; no critical/high unresolved findings | External blocker |
| L6 Support decision | Exact-head and integrated CI, maintained support matrix and docs, explicit owner acceptance of bounded scope; no registry release by implication | #881 integrated and main push passed; owner/reviewer gates remain |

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

## Maintained profile and versioning

The maintained candidate restores only the 20-module proof and executable closure, pinned toolchain/configuration, and four historical fixture files. [Source inventory](../../research/qcontract_lean/maintained-source.json) binds each of the 27 files to its original Git blob. CI stages them from the current checkout without fetching the historical Lean checker. The independent witness benchmark retains its separate historical source pin; it is not part of the checker. The historical fixture launcher is not an acceptance interface.

Interface `qcontract-independent-verifier/v1`: `--version` prints this exact identifier. Required trusted binary SHA-256 is checked before acceptance; use an immutable trusted installation path (digest check is not a sandbox or protection against concurrent executable replacement). Inputs are canonical `qcontract.program/v1`, canonical Transition claim, and `qcontract.clifford-transition-evidence/v1`; stdout protocol v1 is exactly one LF-terminated record: valid:PASS, valid:FAIL, invalid, exhausted, or empty on launcher error. Exit codes 0/1/2 are unchanged. No alternate framed/fast/profile transport is supported. Breaking schema/exit semantics require a new major interface identifier, documented migration, paired corpus and rollback. Compatible fixes require exact-head tests and an updated source/binary manifest. Do not treat a successful version query as mathematical acceptance.

See [review and redistribution packet](lean-review-packet.md) for the exact scope, reproduction, notices and independent gates. No stable release or package publication is authorized by this candidate.

## Integrated maintained v1 qualification

PR #881 exact head be624be896f5a7479e757e6045a89a2d0d9073d9 passed all eight workflows, merged at 75bbdb1854078b09b2a8f18978e504f17c5e9164. Main Lean [48591771254](https://github.com/devfelipenunes/ketary/actions/runs/48591771254) and Alpha [48591771180](https://github.com/devfelipenunes/ketary/actions/runs/48591771180) passed. Exact-head [48585339824](https://github.com/devfelipenunes/ketary/actions/runs/48585339824): 27 source blobs verified, 23 named theorem reports, 534 corpus cases, 2 isolated consumer controls, 8 interface/acceptance controls and 7 synthetic faults. Native digest unchanged; deterministic tar.gz SHA-256 6ebbe8ead947d48ac0a81a1362f608072f7eded06ec0f0bb05bbd29199f77dec. Artifact 16423748311, ZIP SHA-256 23d6e39240113ed3071c22adb4c063959f2612c6c4f9313012bf31f60895d455. No independent approval implied.

See [promotion decision record](lean-promotion-decision.md). Until independent review and redistribution clearance, maintain this as a qualified candidate, not a public stable release. A possible source-build-only support policy is an explicit owner/reviewer decision, not an automatic waiver of legal or review gates.

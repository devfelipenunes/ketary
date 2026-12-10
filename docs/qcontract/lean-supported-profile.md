# Independent Lean verifier — supported-profile promotion gate

Status: requalification candidate, not supported or public release yet (2026-12-10).

## Target contract and scope

Promote a separate, opt-in Linux x86-64 verifier first, not the entire Lean research tree and not the default Python engine. The target is the exact ideal signed-Pauli Clifford Transition profile, 1–1024 wires, at most 4096 gates, canonical ASCII JSON and bounded inputs/work. Other domains, StateEigen, structured-T, arbitrary non-Clifford, hardware behavior and arbitrary JSON remain outside this promotion. No mandatory Lean dependency in the Python SDK.

The producer, trusted expected program and claim, and independent checker must remain separate. A valid FAIL is a mathematical refutation, not a corrupted certificate. A hash binds bytes but is not a publisher signature.

## Exact baseline

- Archived research PR #807, head 230b892b4ea757086b27a3769e4bcd1a39d1a466, closed without merge; five historical workflows succeeded, including [consolidation](https://github.com/devfelipenunes/ketary/actions/runs/47180615579). Do not infer current compatibility.
- Current independent optimized local Alpha: 0.1.0a0+quality.unified.1, SHA-256 0804fe690587a3bbd13c506bc251202a8ce4677ca2f90e6ed7e81df8f6f05a26.
- New requalification workflow builds the pinned historical checker and current exact wheel, runs 390 GHZ and 144 boundary requests plus isolated install. These are repeat controls, not new independent research. CI must pass before claiming current compatibility.

## Candidate acceptance interface

Use the explicitly selected, trusted and digest-verified native binary with `python -I research/qcontract_v0/lean_acceptance_cli.py --binary /path/to/checker program.json claim.json certificate.json`. The candidate accepts only exact protocol records; no fallback. It is not a sandbox for an untrusted executable and its subprocess capture is not a hardened output quota. The previous launcher returns zero for non-acceptance and must not be used as a CI acceptance gate. Six current-wheel acceptance controls are submitted; broader timeout/protocol/adversarial coverage remains required.

## Exit gates

| Gate | Acceptance | Status |
| --- | --- | --- |
| L1 Compatibility | Rebuild pinned checker and current exact wheel; all prior GHZ, singleton, malformed, mutation and budget cases; isolated consumer | CI submitted |
| L2 Mathematical boundary | Exact theorem inventory and allowed axioms; audit composed matrix semantics, masks, singleton, PASS/FAIL; specify TCB including parser, SHA-256, compiler and caller | Historical evidence, current statement audit and independent review pending |
| L3 Stable interface | Versioned input and report format, strict exit codes (0 only valid PASS; 1 valid FAIL; 2 invalid/exhausted/unavailable), strict cardinality, resource bounds, timeout/cleanup, no implicit fallback | Candidate CLI implements strict exit mapping and input limits; six real controls submitted to CI; format, timeout and adversarial review still pending |
| L4 Distribution | Reproducible isolated Linux artifact, manifest and binary/source hashes, documented prerequisites and rollback, licensing and security checks | Pending; historical install only |
| L5 Independent qualification | Named independent reviewer (#788), held-out cases, review findings and retest; no critical/high unresolved findings | External blocker |
| L6 Support decision | Exact-head and integrated CI, maintained support matrix and docs, explicit owner acceptance of bounded scope; no registry release by implication | Pending |

Windows/macOS and general-domain support are separate extensions, not required for the first narrow Linux profile. Keep #35 and #258 governance. Do not close #788 by self-review, or declare production correctness. The first workflow is an engineering step; it does not itself satisfy L2–L6.

# E01–E05 research closure ledger (2026-12-03)

Research only, draft PR #807. Frozen Alpha main 73b6d2f38a6e743619a7c79f41ef3c7d13b97988. No merge, release, outreach or claim of complete SDK soundness.

| ID | Verified result | Remaining gate |
| --- | --- | --- |
| E01 | BoundedMasks 8 named theorems, exact head 98981094d79abfdbdb289d89a697504161f40147, CI 47175269180 job 144499275886 | SingleWireSemantics 10 candidates; fix 575eea8fa78e37de6d5d0f954ec13f00ce7bd47a; check kernel and allowed axioms |
| E02 | Native persistent large-mask latency observed 73.458 ms at 1024/1024; outer JSONL transport parses escaped JSON strings before verifyBytes | New internal LF framing, same verifyBytes, compare 54 pairs and 12 negative pairs; inspect residual inner parser cost, no speed claim yet |
| E03 | Local strip --strip-all derived from audited native executable, 118268504 -> 78735600 bytes, 380/380 requests each, identical output | Rebuild derivative at exact new head, install in isolated directory, test full corpus; portability and reproducible builds open |
| E04 | V3 offline demo and evidence, new source/digests and review protocol | Freeze exact passing head, package original and separately identified stripped binary, source/manifest, installation instructions and raw reports |
| E05 | Review scope and acceptance form prepared | Identify qualified independent human, consent, conflict declaration, independent reproduction and attributed report; no contact or approval yet |

## E01 evidence

Artifact 15759524442 SHA-256 ebae606e2c0da20892eaad250845fcd4165aa97b8b474a73a94b73dcddf37e46; original ZIP hash, CRC and source verified. Eight named reports contain only propext and Quot.sound. 162 qualified named theorem statements cumulative. SingleWireSemantics failure in globalPauli_one_eval: simplifier left definitional globalBasis equality. Candidate closes the remaining goal by rfl, no change to statement. Ten candidates remain outside qualified count. Do not count failed or repeated audits.

## E02 transport experiment

The internal JSONL wrapper carries three escaped JSON strings. The optional native --framed mode takes exactly five LF-terminated fields: budget, SHA-256 digest, original program, original claim, original certificate. Python launcher computes SHA-256 from the original program bytes; restricts to ASCII fields without LF or CR. Lean strips only the delimiter, calls unchanged verifyBytes (same cap, program admission, canonical JSON reconstruction, signed masks, trace and verdict). Default remains JSONL. Partial frame terminates the session; this is not a public protocol or an untrusted digest boundary. The alternate transport rejects multiline inputs before framing and does not claim full input equivalence beyond admitted single-line ASCII canonical payloads. 3 widths × 2 mask sizes × 9 repetitions at fixed 224 gates, alternating order in warm sessions with same native executable. 12 paired negative controls. Separate CI replays full GHZ/single-wire/boundary corpus in the stripped framed mode. No new theorem or claimed optimization until CI.

## E03 local diagnostic

Original SHA256 ed5f16c8dd3052fecd2bb5b793c08bde0869941bb7fd5a802a662b39ae70f7a8. Fully stripped derivative SHA256 35d63f4a578d0a96bd9bbd162d12215fcfbc5221717d5b0a416924e5b9f5629e. Local Python 3.13.5 producer, frozen wheel extracted earlier; 380 requests per binary: 55 valid PASS, 55 valid FAIL, 220 invalid, 50 exhausted; identical stdout SHA256 79ed5187640ae51d0d3b2c9884f90e18ccedfaab3c467c20f5cde6206b7a78f0. 33.43% size reduction. Local regression only, not independent human review or latency benchmark. No replacement of original artifact. New CI copies stripped binary and stdlib launcher to clean temp installation and verifies original and modified certificate without Lean on PATH; then all earlier qualification scripts using stripped framed path. Only Linux x86-64 in this gate.

## E04–E05 review and acceptance

Use the exact passing source, not a mutable branch or unqualified candidate. Review the admitted Clifford Transition profile (1–1024 wires; 4096 gates; bounded input, ASCII names). Verify canonical identity binding, all PASS/FAIL semantics, mathematical phase conventions and normalization caveats, bounded masks, single-wire edge, proof dependencies, parser and launcher trust assumptions, and binary provenance. Review T separately as structured diagonal-block research, not supported by CLI. Reproduce original CI, select held-out cases independently, preserve negative results. Record full environment and SHA-256. No claim of fully verified interpreter, generic JSON, arbitrary quantum circuits, production, hardware, or general performance advantage.

Review is accepted only with a named independent reviewer, conflicts disclosed, attributed report, independently reproduced evidence, severity-ranked findings, remediation and retest of critical/high defects, and explicit residual limitations. Reviewer can decline or propose a narrower scope. No self-review (human maintainer or assistant) counts as independent. See reviewer-response.md in consolidation.

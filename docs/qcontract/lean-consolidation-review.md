# C03 / C05 / C06 — native replay and review checkpoint

## Evidence, 2026-12-03

Exact native candidate `98981094d79abfdbdb289d89a697504161f40147`; [consolidation run 47175269180](https://github.com/devfelipenunes/ketary/actions/runs/47175269180), native job 144499275625 succeeded. Artifact 15760352366 SHA-256 `d6946ef2c55da36bf0d3bbfccc7c7bafd69d0de5dfd065c1cafef44b66829774`, original ZIP downloaded; digest, CRC, source commit, frozen core wheel digest and embedded binary hash checked. Linux x86-64 ELF binary 118,268,504 bytes, SHA-256 `ed5f16c8dd3052fecd2bb5b793c08bde0869941bb7fd5a802a662b39ae70f7a8`. Linked libraries recorded in artifact. Not a signed release; no cross-platform or reproducible-build claim.

- 390/390 GHZ requests and 144/144 boundary requests (112 valid signed single-wire/empty-program certificates: 56 PASS, 56 FAIL; 32 malformed controls), 90 paired timings, four session recovery controls. All on Python 3.12 frozen core, native Lean executable.
- Persistent native startup/first response 27.308303 ms. Medians for 3/3, 64/64, 1024/1024 widths/gates: 0.063485, 0.244349, 73.458208 ms. Python in-process 0.064007, 0.407966, 6.507420 ms. Native maximum sampled RSS 70,815,744 bytes; previous interpreted 1,621,913,600 bytes (different shared runner). IPC boundaries differ from in-process Python. Not peak memory or a dedicated-host benchmark.
- Separate local diagnostic with installed-wheel bytes and Python 3.13.5: 412 requests (81 PASS, 61 FAIL, 240 invalid, 30 exhausted) reproduced identically by original and strip --strip-debug derivative. Output SHA256 `72e3d3d33d4d9cda59ae57dc1f40c83f7f4c779f94a0a870cdcd65a34fccf290`. Derivative 113,908,848 bytes, SHA256 `bbf5ccb6b536b8604809b9fa0ac6f12eaa4873f5eabbcf0aee88bc5259e7b23b`. Size reduction ~3.7%, not a meaningful solution. Concurrent runs are functional tests only. Do not add repetitions to distinct-case counts or substitute the derivative for the audited binary.
- Four-case offline demonstration (GHZ stabilizer, injected X, noncanonical certificate, exhausted budget) reproduced locally without Lean toolchain or SDK imports in the consumer. Fixture generation used the frozen wheel. Reviewer can use the original binary and independently supply separate program/claim/certificate files via consolidation/verify.py, QCONTRACT_LEAN_BINARY pointing at the exact binary.

## C03 remaining gate

154 previously qualified named declarations. New BoundedMasks (8) and SingleWireSemantics (10) remain candidates until their respective jobs pass and axiom reports are inspected. Existing matrix theorem requires distinct partner, existing FAIL theorem proves packed inequality. New proofs address these hypotheses, not arbitrary complex Hilbert-space semantics. Do not weaken statements to obtain green CI. Remaining boundary: SHA256 computed by stdlib launcher on actual program bytes; trusted expected claim separate from certificate; parser/decoder correctness not proved for all Python encodings; compiler and runtime in TCB. The JSONL digest parameter is a trusted internal protocol and must not be exposed as an independent public identity check. Distinguish valid:FAIL from invalid evidence. C03 final acceptance requires exact admitted profile, statement audit, and held-out controls selected independently.

## C05 next gate

Inspect profile of numeric JSON parsing/canonicalization and nested protocol allocation for wide masks before choosing an optimization. Keep reference/native results, measure end-to-end with same bytes and budget, include startup, warmed session, memory, distribution size and rejected inputs. Prefer build/link specialization only if parity tests and complete artifact provenance pass. Native size remains a distribution cost. No general performance claim.

## C06 review handoff

Reviewer reproduces from exact source and Lean 4.32.2, audits original hashes, runs proof and application workflows, checks canonicality and binding, selects independent held-out cases and records findings/conflicts. Report severity, exact input, expected/observed, source commit, reproduction environment, proposed fix and retest. A local reproduction by project assistant is not independent human review. Reviewer unassigned; no external outreach, submission or authorization of release. See lean-independent-review-plan.md. Main remains frozen, PR #807 research only.

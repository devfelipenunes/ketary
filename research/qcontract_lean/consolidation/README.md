# C01–C06 consolidation — experimental research, not Alpha runtime

Baseline research head: 83d067385211e5cdb89f03ce1421a032e6908376 (20/20 matrix, 4/4 workflows). Frozen core wheel SHA-256 d1a439909285da53cc5906c558e45f711847b1eff04eba5b0cd548f5ab33c1ab. See frozen-evidence.json for original artifact API identities; verify bytes rather than trusting metadata alone.

## C02: independent replay consumer

Use Lean 4.32.2 and Python 3.12 stdlib. No QContract imports in verify.py; the Python SDK is only used by qualify.py to generate and cross-check examples. On Linux, from repository root:

```sh
cd research/qcontract_lean
export LEAN_PATH=.
for mod in LocalPauli CertificateSoundness CircuitSemantics WidePauli WideCertificate MaskBoundary TraceBoundary JsonTrace PackedRefinement PackedCertificate VerdictBoundary; do
  lean -o "$mod.olean" "$mod.lean" > "$mod-build.log"
done
python consolidation/verify.py /absolute/program.json /absolute/claim.json /absolute/certificate.json
```

Program and claim must be separately trusted inputs, not blindly extracted from untrusted evidence. The stdlib launcher computes SHA-256 of the exact program bytes it sends to Lean. The Lean raw JSON consumer reconstructs canonical encodings, parses gates and masks, verifies the trace, checks claimed PASS or FAIL. Outputs valid:PASS, valid:FAIL, invalid, exhausted; valid:FAIL means the violation evidence was valid, not that the contract passed. The JSONL protocol is internal and expects trusted digest from launcher, not a public raw-input service. ASCII claim subset, little-endian canonical Clifford Transition only, 1–1024 wires, at most 4096 gates and 8 MB per input, logical budget 1–2,000,000. Unsupported operations fail closed. No authenticity, arbitrary Unicode equivalence, full Python interpreter proof, normalized complex embedding, hardware or production promise. Lean --run prototype, not a packaged native binary.

## C03

EndToEnd.lean composes accepted typed PASS into the matrix relation conditional on a distinct partner function (width >= 2), and the scalar-formula model into PASS/FAIL replay. Single wire runs in the executable; the global theorem for n=1 and FAIL projection injectivity remain open. Parser/sha256/canonicalization semantics and actual Python execution are trusted/tested boundaries, not proved here. Five new theorem candidates; not counted until CI.

## C04 and C05

Analytically derived repetition-code/GHZ encoder transition invariants, widths 3/5/9/64/1024, X error on wire 1; 30 certificates (expected 25 PASS and 5 FAIL), 330 tamper/identity controls, 30 exhausted controls. Input bytes from frozen wheel, check Python replay and Lean independently. No error correction recovery, fault threshold, noise/hardware, or quantum advantage claim. Timing compares process-inclusive Lean --run and in-process Python replay on identical bytes, not symmetric boundaries or a speedup claim. Host controlled, persistent process/compiled CLI and RSS measurements remain open.

## C06

Independent reviewer must reproduce exact-head reports, examine proof hypotheses, parser and identity trust, witness equality and mask bounds, malformed inputs, scope and benchmark protocol. Return signed/attributed report with conflicts, findings by severity, reproducer and retest status. The maintainer/AI cannot sign as independent reviewer. No outreach or submission made here. See docs/qcontract/lean-independent-review-plan.md. Release remains separate and gated on owner approval, legal/provenance and external review.

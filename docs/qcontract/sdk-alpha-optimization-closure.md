# Alpha optimization closure — final candidate

Freeze feature scope at O07 + O09 replay acceleration. No new gates, domains,
public signatures, checkpoints format, or publication. O07 integrated
70bfe868cef392368d5ab53a4beceaf5a2cad9a4 remains the safe rollback point.

## Evidence and decisions

- O02 same-runner 1024 wires/30000 gates/64 claims: R05 3524.617 ms,
  E05 783.182 ms, O01 80.286 ms nonportable (43.90x versus R05).
  Stim text cold 106.915 ms, warm 31.913 ms. No universal speed advantage.
- O07 #794: 13/13 workflows, 25/25 science jobs, three OS; independently
  checked 7 ZIPs, 6 manifests, 27 wheel copies, 837 RECORD rows, five
  distinct hashes. Core SHA256
  25165d177c1ede6f8d4c2613b3c455446afd86e7509d761db6ec8224a7eba86b.
- O08 #795: trusted-fixture replay prototype, 48 subprocesses, peak median
  RSS 44,012 KiB and 45,176 KiB at 1024 wires, 64 claims, with/without
  checkpoint variants; 37.08x no checkpoints and 25.71x with checkpoints.
  These prototype speeds are not the public parser benchmark.
- O09 #796 missing Operation import found in source review; fixed here.
  O10 #797 public parser benchmark included on the exact same candidate.
- No additional producer-checkpoint optimization in this alpha. Preserve
  v1 bytes, logical budgets and independent replay, prioritize closure.

## Mandatory promotion gate (not yet satisfied)

1. Canonical installed-wheel qualification on Linux/Windows/macOS, frozen
   API and exact evidence fixtures, new full-parser/tamper/quotas tests.
2. Full 25-task scientific regression and all triggered workflows green
   at this exact PR head. Older green runs cannot qualify a changed head.
3. O10 real parser profile completes, identical evidence SHA and verdicts,
   compare scalar and table routes, no general speed claim.
4. Download exact-head Alpha artifacts; audit CRC, manifest commit/hash,
   RECORD entries and cross-platform core parity. Do not substitute older
   wheel hashes. Verify merge tree equals qualified head.
5. Prepare updated offline core-only pilot with exact candidate wheel,
   SHA, Python 3.12 instructions, immutable commit and documented scope.

If any gate fails, preserve O07 and do not merge. Document limitations:
ideal admitted profiles only, no device proof, logical work vs physical
resource limits, no signed release or independent external human review,
human developer pilot still pending. Separate explicit decision for
publication and main promotion. Research corpus and quality experiments
remain separate from the product runtime.

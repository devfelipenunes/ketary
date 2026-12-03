# FRQ round 2 — recalculation and corrections

Baseline runtime: main 9f932f7678768d45d1a8ac40be6679a869955395. Prior audit head 261830a066b586390171b0f16ea0514bb437bcbf. No runtime feature changes, release or merge authorization.

## Observed results

Run 47114772794: 3/3 Python 3.12 platform jobs passed. Run 47114772566: 4/4 Alpha jobs passed. Run 47114772537: repository surface failed because FRQ workflow was absent from retained_workflows. Added it without relaxing the checker.

Downloaded and independently verified ZIP SHA-256 against API digests and CRC for artifacts 15723424007 (Linux), 15723883137 (macOS), 15724033149 (Windows). Checked three wheel hashes and 132 RECORD rows. Recomputed counts from 600 raw contract rows per platform; identical rows across platforms. 300 seeded circuits repeated per platform, 900 backend comparisons per platform, 1200 verdicts per platform: 242 PASS, 462 FAIL, 496 UNSUPPORTED. Across platforms: 2700 backend comparisons, 3600 verdicts (2112 definitive, 1488 unsupported), zero definitive oracle mismatches, 900 replays, 1800 execution gates, 333 verdict mutations, 2985 changed-byte mutations. Same seed and workloads, not 900 independent circuits. Maximum amplitude discrepancy 1.1710090180710446e-15 (Windows). 58.67% definitive, 41.33% unsupported in this deliberately mixed diagnostic; not a universal support estimate.

## Provenance

The Alpha workflow uses download-artifact followed by shutil.make_archive on extracted directories. Matrix artifact_sha256 therefore describes a repacked ZIP, not original API archive. Both layers must remain distinguishable. Added explicit archive_digest_scope to both CLI reports, preserved existing checks. Original 7/7 API hashes and inner manifest hashes were verified in R01.

Three FRQ wheels differ in ZIP metadata/RECORD ordering and Windows METADATA line endings only; all executable members match audited main core. Independently reproduced the existing canonical_python_zip algorithm in the local inspection: all three normalized to d1a439909285da53cc5906c558e45f711847b1eff04eba5b0cd548f5ab33c1ab, exactly the qualified main wheel hash. Updated FRQ and application pipelines to normalize before install and retain wheels. Application workflow will reproduce evidence on the canonical wheel; past app binary identity remains unproven until rerun.

## Scientific recalculation (prior #805 raw results)

A05: quantum 45%, linear 48.125%, RBF 91.875%, polynomial 89.375%; quantum trails RBF by 46.875 percentage points. A07: 47/384 (12.24%) quantum vs 227/384 (59.11%) feasible uniform, difference -46.875 pp. A06: 6/9 strict wins versus uniform and 6/9 versus greedy; no ties. At 1024 wires, parser median scalar/table 9562.569747/291.789887 ms without checkpoints (32.77x), 9756.374729/445.930640 ms with checkpoints (21.88x); shared CI only.

## Changes and residual gates

- F01: cause identified, labeling correction implemented, final CI pending.
- F02: core/native distribution names, imports, CLI and main install guide reconciled with actual metadata. Historical closure clearly labeled; final docs checks pending.
- F03: independent human mathematical/security review remains a hard blocker, issue #788. No substitute.
- F04: retain core-only release recommendation; actual optional license clearance and target-linked inventory remain open.
- F05: normalized application workflow and attached exact wheel; rerun pending.
- F06: reconciled all 60 historical rows with explicitly recorded updates: 14 verified, 39 partial, 2 pending, 5 external. Crosswalk is not a new acceptance certification; outstanding clauses remain.
- F07: original diagnostic successfully repeated on all three supported platforms; new expanded controls and normalization still require exact-head CI.
- F08: dedicated host and external studies not performed; only eligible deferrals may be owner-approved.
- Repository inventory corrected to retain FRQ audit workflow; no bypass.
- Expanded adversarial test covers compact, checkpointed and specialized reports, identity mismatch, insufficient budget and execution blocking. No new results yet on expanded test.

No critical/high finding is waived. Main unchanged. Do not tag or publish until final CI, artifact review, and required independent review.

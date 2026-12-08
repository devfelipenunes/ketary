# Local quality candidate promotion decision

Source baseline 006e87629329bcc8b3608a7445e5ffb230ca1e9e; frozen normalized wheel SHA-256 1295b9465324816e3130cc95ec43dbbc24b893eccad6a34cb8fbdfa157f15dcb. Current main 0f8dd26c9fbfd3978e9b57b56b53a0b4cb444add (post-merge Alpha run 47938009122 passed). Core package paths unchanged versus frozen source. #872 head 9b1f6e69ea7c5ca43041054aff2348f3d390f449 all 8 workflows passed. Candidate `0.1.0a0+quality.unified.1` is separately versioned; do not reuse the original version for modified bytes.

## Observed measurements

Downloaded original run 47920415901 artifacts; archive SHA-256 verified and CRC passed:
- Linux 16110481399: 255af8087cc1b63e5ea96c20919b4314822aea088c7017ee80164bcad00a3f0a
- Windows 16109765556: b236644990932166061c204599737e01781f28b7f7e6f0cdf338772e8e2801bd
- macOS 16109224429: 62e5e3e6c846b602c06aa062e96cbd1d049a7a1264346154a88cd16c93bfb4d3

Median of three session medians, each 21 repetitions, reconstructed baseline vs unified. Shared CI, not dedicated host. Milliseconds:

| OS | 1024/64 verify interval 0 | 1024/64 replay interval 0 | 30000 gate JSON |
|---|---|---|---|
| Linux | 14.7792 → 8.7557 (40.76%) | 10.9532 → 5.4736 (50.03%) | 36.8554 → 18.6605 (49.37%) |
| Windows | 7.2400 → 4.2771 (40.92%) | 5.3711 → 2.6410 (50.83%) | 19.4410 → 8.8795 (54.33%) |
| macOS | 9.6099 → 5.0110 (47.86%) | 7.1716 → 2.9327 (59.11%) | 21.4823 → 11.1290 (48.19%) |

All 54 phase/OS medians improved; no median-of-session-p95 regression over 5% in these 54 cells. Import-only separate fresh-process medians Linux +0.48%, Windows −4.41%, macOS −7.62% elapsed; shared variability not statistical significance. Three unified preview XML suites each 230 tests: 685 passed/5 skipped, zero failures/errors. All 13 workload ledger rows equal across profiles/sessions; 24 factory ledger rows and 5 rejections per OS identical. Rebuilt benchmark baseline wheel hashes differ from historical normalized wheel; do not conflate them. Separate max-size serializer traced allocation evidence is not RSS.

## Architecture and documentation rubric disposition

- Boundaries: 39 core modules, zero mandatory external deps; optional imports scoped. Preserve canonical source ownership and independent checker; candidate has no Beta API.
- Cohesion: centralize typed claim construction in contracts; authoring wrappers preserve signatures. No blanket deduplication of independent proof/replay logic.
- Graph: 139 to 138 total static edges, 132 non-function-local edges unchanged, one lazy SCC to zero on all three OS. AST scope excludes dynamic graph guarantees.
- Compatibility: installed factory and workload ledgers, exact signatures and regression green; new artifact-level cross-version rollback gate pending.
- Maintainability: record each of four changed runtime files, rationale and immutable version; review source ownership and remaining high-severity findings before scoring 10/10.

Documentation: 12 root exports, 28 declared methods/properties, 7 CLI commands, 11 active guides with 59 local destinations and 4 fragments, no missing target. Installed docs/signature/example checks green. Optional boundary inventory is not exhaustive optional API documentation. Independent reader feedback remains open. Keep frozen [canonical profile](current-profile.md) unchanged until the next decision; avoid competing install instructions.

## Promotion gate

Rebuild and normalize both separate wheels; require exact historical baseline hash, verify RECORD and metadata, reject corrupt candidate, require exactly four changed runtime files. Offline install baseline, export compact and mixed evidence; uninstall, install unified, independently replay original files and produce equal bytes; verify signatures, architecture and automated DX; uninstall and restore baseline, replay candidate evidence. Each platform must pass. Record normalized candidate hash per platform and compare identities before selecting one recommended local wheel. No wheel upload/tag/registry action or canonical runtime replacement in this PR. This is local promotion readiness, not full release clearance. #863 dedicated host/competitor matrix, #865 independent research review, #866 actual trials and #258/#35 governance remain pending. No new functionality.

## #873 result and artifact identity stop

Merged at 3f8f345d7b60df8615b61f857fdabef152c37153; eight exact-head workflows passed. All three platform promotion jobs verified the original normalized baseline SHA, RECORD, four changed runtime members, seven identical exchange files, forward/backward replay and rollback. Linux/macOS candidate hash 0804fe690587a3bbd13c506bc251202a8ce4677ca2f90e6ed7e81df8f6f05a26; Windows 40b02451390b670fa04e0aa7a867733bb8dc4e38545799254021b024b99b42de. Functional qualification is not identical-artifact qualification. Likely cause: generated Python files written via platform text mode, unlike the LF frozen checkout. Correct generation to explicit LF, not ZIP rewriting of source. Assert LF before build, record per-member SHA-256 and require exact three-platform identity in a matrix job. If differing, fail with a member-level diagnostic. No switch of recommended local wheel until this gate passes; previous frozen hash remains required.

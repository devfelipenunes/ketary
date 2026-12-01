# Master cycle 2 — independent matrix report audit

Reinspection of #689 run 46637198698, candidate 539e767698ecd553f7114433262d5eca1065a41d, frozen #674 source 3c89fb1299fbbf49541a12b6eaed21caf08b8cc3. Run 5/5 jobs successful. #689 merged bf6994aa96cc14ddb48e2faf85b66dc6a4ca0ae3. #687 and #688 also qualified (4/4 Alpha each) and merged d36851744e2cecb81394ad907a37ec03b8152b47 and 9bc2155599e1890e4827adccbd94798e780de5fc. Five changed blobs match the qualified candidates. Post-merge execution unconfirmed.

| Platform | Artifact ID | Downloaded ZIP SHA256 |
| --- | --- | --- |
| Linux | 15482870630 | ceb0aa0749b63730436b3cd475caecc26a5dace113eb39e3f7b542f11217c174 |
| Windows | 15482575812 | f29dbdc4caf1dff9ef8bab50bae9dec1b32ea58da90242c15d54b85d440a59db |
| macOS | 15483125521 | 0bcccc3f64974c329b514acf01110b85b3f74288f18f43260c118a61aa140ea0 |

All three ZIP digests matched GitHub, CRC and duplicate checks passed. Standalone auditor scripts/release/master_c2_matrix_audit.py run locally (Python 3.13.5, standard library only; audit of supported 3.12 reports, not SDK execution) verified 12 profiles, expected component identities and versions (2/5/12/14 including pip), all smoke verdicts, missing engine and fresh recovery outcomes. Eight mutated reports rejected: wrong commit, duplicate platform, missing profile, wrong version, missing dependency, failed smoke, failed recovery, accepted missing engine. This is an audit of reported evidence, not a second 12-environment execution or independent replay of mathematical certificates. Reproduce with python scripts/release/master_c2_matrix_audit.py linux.zip windows.zip macos.zip using the original archives above.

All 3 combined profiles have 40 observed license-related files. SciPy has 5 observed files despite absent License-File metadata; antlr4-python3-runtime has legacy BSD metadata and no files matching the inventory selector, not proven absent from all distributions. Legal review and target-linked SBOM remain open. 30 observed staged wheel entries (18 unique wheel names) are evidence for #690's pre-install allowlist; not independently trusted provenance. No new advisory scan or public package build.

B/M/F: 12/12 frozen local profiles qualified, 3/3 recovery and 3/3 missing-engine checks; final public RC matrix still pending. D/E/J: installed Python inventory and license observations advanced; K/S: report mutation controls only. No public identity decision, publication, external users or new runtime features.

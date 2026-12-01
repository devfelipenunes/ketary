# Next-session architectural qualification (rounds 12–15)

Candidate only. Do not merge or publish the frozen Alpha. No new runtime features.

Baseline: `41222d21f6927b715f842adcfc7189b383507895` (PR #652), 13/13 workflow runs passed. Installed core and pinned native profile integration passed; artifact run 46507752805. Alpha matrix and standalone wheel passed on Linux, macOS and Windows. Requalify the new exact head after this change.

| Gate | Evidence / disposition |
| --- | --- |
| F01 CI | baseline passed; new head pending |
| F02 Memory | 100k-evaluation screening, retained Python allocations after GC and Linux current/peak RSS; results pending |
| F03 Endurance | 100k evaluations per installed profile, cache and fault recovery; pending |
| F04 Performance | existing same-run comparisons and RSS diagnostics are preliminary; dedicated host #100 remains open |
| F05 Limits | existing gate, trace, width, quota, chain and cache boundaries passed in both integration profiles |
| F06 Adversarial | existing mutation controls plus new isolation/failure checks; external independent audit not performed |
| F07 Mathematics | existing differential checks and new independent two-qubit amplitude oracle (authored here); pending |
| F08 Cache | existing byte/entry/identity/eviction controls; new long-run isolation and recovery pending |
| F09 Distribution | baseline Alpha and standalone matrix passed; exact new head and scope-specific dependency review pending |
| F10 Documentation | experimental API, single-threaded, trusted-process cache, Clifford-only portable evidence, explicit native opt-in; no promise of resource proof or native portable evidence |
| F11 QBricks | research, nonblocking; no reproduction claimed |
| F12 Freeze | blocked until mandatory gates accepted; preserve baseline and candidate branch |

Reproduction: install candidate core wheel in Python 3.12, optionally install the two pinned Alpha wheels using the existing CI recipe, then run `python -I experiments/next_final_endurance.py [--native]`. Default 100,000 evaluations; 2,000 warmup not counted. Ten interval snapshots and a post-clear snapshot. Preliminary screening budgets selected for this round: retained traced Python growth <= 2 MiB and current RSS growth <= 64 MiB after clear/GC. These are investigation triggers, not evidence of absence of leaks or a controlled performance benchmark. Do not relax them after observing results without documented justification. Native RSS remains process-level. Independent external review and dedicated-host timings remain separately tracked. No tag, upload or promotion authorized by this document.

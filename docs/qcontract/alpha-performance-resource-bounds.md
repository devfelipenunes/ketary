# Resource bounds follow-up
Parent #812 exact b591b3fc1ea4c2293fd2a3a00ca9a5cb3cf6f739. All 15 jobs
of parallel qualification passed. Direct producer 14 cells/OS, 96
controls/OS; 41/42 improved. For 1024/4096 PASS JSON to binary e2e
Linux 84.797272 to 43.357941 ms, Windows 111.6603 to 47.4667 ms,
macOS 82.303416 to 32.81375 ms. Traced peak 9,422,028 to 2,366,410 B.
MacOS fresh consumer RSS lower; Linux ru_maxrss inconclusive. Local
Python 3.13 pilot reset /proc/self/clear_refs with value 5 after loading
one format, five pairs, median VmHWM 106464 vs 100332 KiB. CI now
records VmHWM and VmRSS and whether reset succeeded. Not a portable
memory claim; no forced assertion when reset unavailable.
Bounded persistent dispatch is research-only, local trusted inputs,
max pending 2*workers (max32), explicit request/bytes/work caps,
ordered results, stop-admission and failure recovery. It does not
terminate active tasks; no runtime API promotion. Compare warmed
serial/map/bounded on 32 and 128 requests. No release or merge.

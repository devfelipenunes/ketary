# Contract-first roadmap — candidate evidence ledger

Observed 2026-11-28; local Alpha, not a release. All 30 independent
candidate CI jobs succeeded. Raw artifacts from all 12 runs/platforms/seeds
were downloaded and inspected. The combined tree requires fresh CI.

| Front | Exact candidate | Evidence |
|---|---|---|
| R01 | #552, main 089149c | 25 workloads, 157 primary scenarios; full suites also executed within #553/#555 |
| R02/R03 | #553, 0f3da99 | run 46200125296; artifacts 15285302013, 15284763148, 15284683156 |
| R04 | #554, 97c903a | runs 46200346462 and 46200346525; six artifacts below |
| R05/R06 | #555, 6119f73 | run 46200460601; artifacts 15284813406, 15284633733, 15285537945 |
| R07 | #165/#462 | protocol candidate only; independent reviewer and actual evaluation outstanding |
| R08 | combined candidate | fresh integrated qualification and acceptance pending |

## Non-Clifford phase-GHZ

All three OSes gave the same verdict totals: 103 PASS, 15 FAIL,
22 INCONCLUSIVE, 0 UNSUPPORTED; 118 correct decisions of 140,
zero incorrect determinate decisions. FAIL means an actual defect
was correctly refuted, not a test failure. At logical budget 1,000:
54/70 conclusive; at 100,000: 64/70. All six high-budget non-decisions
are global-X coherence for one T per wire or one T per wire plus one
at widths 16, 32, 64. Endpoint ZZ remains decidable. The structured
phase-GHZ family is not a general non-Clifford scaling result.
Next optimization hypothesis: compress repeated phase contributions
only when mathematically justified; require independent general
Clifford+T controls and exact work accounting, not a special-case claim.

## Matched contract quality

Each OS independently reported 4/7 defects detected by the Z-only
contract and 7/7 by all four generator contracts. Full numeric
operator baseline also detects 7/7. Three valid variants accepted.
Named refuted properties are diagnosis, not root-cause inference.

## Legacy SDK benchmark audit (not QContract verification timing)

Common workload artifacts 15284848121, 15285572351, 15285681711:
63 case-seed combinations, four SDKs, three measured stages, 30
repetitions. Idiomatic artifacts 15285497817, 15285208823, 15284853021:
45 case-seed combinations, four SDKs, 30 end-to-end repetitions.
Largest strict common-workload semantic deviation <= 4.01e-16;
largest idiomatic absolute error <= 1.00e-15 across these artifacts.

Descriptive median of per-case-seed end-to-end median ratios to Qiskit
(lower is faster; no pooled raw samples or statistical superiority):
| Route | Common (63) | Idiomatic (45) |
|---|---:|---:|
| Ketary | 1.069 | 1.397 |
| Qiskit | 1.000 | 1.000 |
| Cirq | 2.007 | 2.765 |
| PennyLane | 2.399 | 3.460 |

Shared Linux runners differ (Azure/AWS); these are exploratory
descriptions, not dedicated-host or general speed claims. All 72 RSS
peak-delta measurements were zero. This high-water-mark metric failed
to resolve incremental allocations; no memory advantage is supported.
Repair profiling methodology before interpreting RSS; #100 stays open.

## Exit decision

Preserve the 25-application count. Combined candidate must run all
15 jobs (six general SDK, three installed-wheel Alpha, six benchmark
seed jobs) and preserve all earlier methodology and application checks.
Retain exact source revisions and artifact IDs. Main push qualification
for #552 was not exposed by the PR-only workflow lookup; the #553/#555
descendant candidates ran the prior suites, but that is not a direct
main-push result. No publish, external study result, API or engine change.

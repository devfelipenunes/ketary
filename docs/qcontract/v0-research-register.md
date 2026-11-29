# QContract — research and API improvement register

Owner direction: improve ordinary Python API, mathematical expressiveness,
scalability and practical adoption; no new language or DSL. This research
track refines the existing 60 V0 deliveries, FND01–10, G01–09, LEAN01–05
and S01–05. It does not silently expand V0 release scope.

| Track | Research deliverable | Acceptance | Crosswalk |
|---|---|---|---|
| P01 | Python authoring and API | same semantics, explicit mutation/snapshots, typing, measured task outcomes | W03/W04/W09 |
| P02 | mathematical semantics | gate/phase/wire conventions, independent dense and negative controls, ten families | FND02/W03/W04 |
| P03 | specification quality | signed Pauli consistency/redundancy, independent small oracle, distinguish existence from reachability | G03/W04/W06 |
| P04 | composition | mapped wire and intermediate-domain preconditions; negative controls | FND06/W07 |
| P05 | Lean | LEAN01–05, pinned build, theorem statement/axiom audit, certificate fixture | W05/W06/W07/W10 |
| P06 | scale | S01–05, structured and random profiles, explicit budget and independent comparisons | W05/W08/W10 |
| P07 | approximate guarantees | separate exact/bounded/statistical semantics; error bound and threshold controls | G01/W04/W06 |
| P08 | resource/compile | logical counts/depth and bounded verified rewriting; no implicit physical estimates | G02/G04/W07 |
| P09 | diagnostics/trust | evidence binding, invalid/unavailable/exhausted, tamper and resource controls | G06/G07/W06 |
| P10 | integration | optional Qiskit, documented OpenQASM subset, clean installation and parity | W02/W08/W12 |
| P11 | external evaluation | frozen licensed corpus, matched properties, all failures and exclusions | G09/W10 |
| P12 | developer/agent adoption | external users, held-out tasks, actual matched trials and independent review | W09/W11 |

Cycle: freeze hypothesis and baseline; reproduce reference and negative
controls; isolate candidate; execute independent tests and measure cost;
critique and choose integrate/correct/discard; qualify combined tree and
update evidence. After two iterations with no measurable benefit, stop
or revise the hypothesis. No perpetual feature expansion. External
participants, dedicated hardware and Lean reproduction remain separate
requirements. CI passing alone is not evidence of adoption or novelty.

## Iteration 1

PR #568, head ce66a0d32752d36be3812160f57c5faeefa03e30:
- P01 ordinary Python builder, explicit wire mapping, immutable snapshots,
  named state/transition factory functions. Experimental internal surface,
  not a public API.
- P03 signed-Pauli common +1 eigenspace consistency, rank, dimension,
  redundancy and conflict names; rejects mixed domains. No reachability
  claim. Tests 240 authored seeded small plans against an independent
  dense numerical kernel-rank oracle plus targeted sign controls.
- P08 logical resource limits/counts and ASAP depth; 80 seeded independent
  dependency-graph comparisons. No hardware cost or functional proof claim.
- CI three-platform prototype workflow. Await exact-head status; do not
  claim completion until verified. No new runtime API or release.

Next candidate should consolidate #564–566 and #568 against current main
and requalify; avoid separate overlapping workflow merges. The remaining
ten-family engine bridge, installed packaging, research baselines and
external trials remain outstanding.

Notion research register:
https://app.notion.com/p/4279c563042581bebd1cf1074c78ec8a

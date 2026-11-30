# V0 comparative evidence — bounded pilots

These are engineering evidence from the existing roadmap and cited PRs, not an independent publication or official benchmark ranking. Results describe specific fixtures; do not add their denominators together.

| Comparison | Evidence | Scope and known loss/exclusion |
|---|---|---|
| Qiskit / native | #579/#582: 180 queries per OS, 540/540 agreement in the overlap | Not 540 distinct circuits; only admitted widths 2–64, no general correctness |
| Stim 1.15.0 | #580/#582, run 46320735156: 300/300 exact signed Pauli images, 75 circuits | Clifford, 64–1024 wires, not arbitrary simulation or timing ranking |
| MQT Bench 2.4.0 | #590: 30/36 admitted in five families | Excluded six cases; verify exact fixture manifest before repeating |
| MQT QCEC 3.12.0 | #595, run 46448600874: 36/36 classifications | 12 strict, 12 up-to-phase, 12 inequivalent; QCEC numeric tolerance; not equal formal assurance |
| Benchpress 1.0 subset | #605/#607, comparative run 46455572910: four admitted constructions/manipulations, all equivalent | 100-wire case excluded (180220 lowered ops >100000 cap); no official Benchpress score |
| QuCheck 0.0.2 | #605/#607, same run: 4/4 matched, two correct and two mutants | Qiskit 1.1.1, 512 shots, alpha .01; statistical result vs exact property, not equivalent guarantee |
| Lean 4 | #570/#576: abstract composition and finite local Pauli table | Not a proof of the Python/Rust implementation, decoder or arbitrary quantum semantics |
| QbC/QBricks/VOQC | existing [scientific foundations](v0-scientific-foundations.md) | Methodological prior art; no blanket superiority claim |

Benchpress admitted widths 4/8/20/32: source operations 160/640/4000/10240; transformed 597/2291/14573/37473. Keep source version, seed, excluded workloads and exact hashes. Shared-runner timing is exploratory. Earlier recorded cached inverse comparison has losses (prepared minimum ratio 0.309, Qiskit ~3.24x faster); do not suppress them.

## Reproduction and claim policy

Use immutable source SHAs and attached raw manifests/results from [#582](https://github.com/devfelipenunes/ketary/pull/582), [#590](https://github.com/devfelipenunes/ketary/pull/590), [#595](https://github.com/devfelipenunes/ketary/pull/595), [#605](https://github.com/devfelipenunes/ketary/pull/605), [#607](https://github.com/devfelipenunes/ketary/pull/607). Verify digest and compare versions, input admission, guarantee, output materialization and budgets. Report losses, exclusions, timeouts and unresolved results. Controlled host #100 remains an external gate. Without it, do not claim general speed superiority. The distinctive contribution is explicit contract-first intent and bounded evidence, not universal superiority over existing SDKs.

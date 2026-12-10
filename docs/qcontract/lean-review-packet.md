# Independent Lean checker — review and redistribution packet

Candidate only. This packet is for #788 and #35, not an attributed reviewer report or approval.

## Reproduce the exact candidate

Use the exact successful pull-request head, not a mutable branch. On Ubuntu 22.04 x86-64, Python 3.12 and Lean 4.32.2, run the repository's independent Lean verifier workflow. Source closure: [27-file pinned origin inventory](../../research/qcontract_lean/maintained-source.json), 20 Lean modules plus three toolchain/configuration files and four qualification fixtures. The local checkout is now the build source; the historical SHA is provenance. Qualification requires the binary to match bc76babf1e9faa005fff0914b505747a53c217ccff9f7ec39888b13cb7e03a73. Optimized wheel SHA-256 0804fe690587a3bbd13c506bc251202a8ce4677ca2f90e6ed7e81df8f6f05a26. Preserve raw reports, theorem-statement output, axioms, toolchain/version, linked-library listing and notices, package manifest and ZIP/tar hashes. No artifact identity may be substituted without a new qualification.

Previous qualified baseline: #879 run 48568818759, artifact 16416379805 (ZIP SHA-256 14c3f9e2c1011c348cfcf3755bc54af5be090ed34574f5456d595194505472ff), 534 certificate corpus cases, 2 isolated consumer cases, 6 actual CLI controls and 7 synthetic faults, 23 named theorem reports, 4 package checks. New candidate adds version and binary-digest controls and exact statements via Lean #check. Prior results are not independent held-out results.

## Mathematical review map

| Layer | Source and review obligation |
|---|---|
| Signed local algebra | LocalPauli, CertificateSoundness, CircuitSemantics: signs, phases, gate order, generator agreement |
| Width and spectator semantics | WidePauli, WideCertificate, SpectatorSemantics, GlobalPauli, WideMatrixCertificate, DirectGate: indexed wires, spectator identities, actual matrix representation and assumptions |
| Packed checker | MaskBoundary, TraceBoundary, PackedRefinement, PackedCertificate, VerdictBoundary, ScalarRefinement: finite masks, work bounds, trace, correct verdict and scalar refinement |
| Composed theorem | EndToEnd, BoundedMasks, SingleWireSemantics: admissible assumptions, matrix equality, singleton and failure theorem |
| Concrete executable | JsonTrace, VerifyCli: canonical bytes, expected claim, SHA-256 binding, admission and relation of parsed inputs to proved model; verify reference parser path, not alternate transport |

Review all exact statements (including quantified hypotheses), allowed axioms propext, Quot.sound and Classical.choice, no admitted unproved theorem in the qualified proof path. Kernel theorem reports are not a proof of the complete Python SDK, JSON codec, SHA implementation, compiler, OS or physical execution. In particular check whether the decoded request establishes each formal admission hypothesis; gaps must be recorded. The supported candidate is ideal signed-Pauli Clifford Transition only, 1–1024 wires, <=4096 gates, canonical ASCII and explicit bounds. Native binary, trusted caller, independent expected program/claim, digest computation, parser, Lean compiler/runtime and OS remain trust assumptions.

## Licensing and provenance

Lean upstream publishes Apache-2.0 [LICENSE](https://github.com/leanprover/lean4/blob/master/LICENSE) and a [bundled third-party license inventory](https://github.com/leanprover/lean4/blob/master/LICENSES). Master is background only, not proof of exact v4.32.2 redistribution compliance. The workflow captures actual installed toolchain notice paths and hashes, toolchain version and linked libraries. Review the exact toolchain's license/notice texts, static archives actually linked as well as dynamic libraries, required notices, origin of QContract source, and packaging rights. No assumption that ldd identifies static dependencies or that a project license covers them. Record unresolved items, copy required notices into approved distribution, and obtain owner/legal clearance where necessary. Internal artifact remains non-public; a source inventory and checksums do not provide signed provenance.

## Independent review form (unfilled)

- Reviewer identity, affiliation or relevant expertise; consent and independence/conflict declaration.
- Exact candidate SHA, toolchain, artifact hashes, reproduced commands and results.
- Independently selected positive, negative, mutation, unsupported, budget and semantic boundary controls; retain all outcomes.
- Findings with evidence, severity, affected theorem/assumption/implementation, disposition, remediation and retest.
- Explicit residual assumptions and recommendation: accept bounded profile / narrower profile / reject; date and attributed written approval.

No reviewer assigned or approval claimed. Owner must accept the exact bounded support and compatibility contract after independent findings are resolved. No registry upload, stable designation or public distribution is implicit.

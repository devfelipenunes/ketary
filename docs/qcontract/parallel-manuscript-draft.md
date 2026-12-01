# Quantum Contract-First: engineering evidence (working manuscript)

## Abstract draft
We investigate an ordinary-Python contract-first workflow for bounded ideal
quantum software. A typed immutable specification captures mathematical
intent separately from circuit construction. A verifier distinguishes a
property established, refuted, unsupported, or unresolved under budget.
For admitted Clifford predicates, a portable trace supports an independent
replay algorithm. The engineering question is whether explicit intent and
replay improve reproducibility and regression detection, not whether every
quantum program is verifiable or whether this SDK outperforms all simulators.

## Semantics and scope
For program P with unitary U, Transition asserts U† B U = A on all inputs;
StateEigen asserts B U|0> = U|0> on one initial state. These are distinct.
For the admitted finite Clifford+T/native domains, additional typed
predicates have narrower algorithmic preconditions. An inconclusive verdict
is never a PASS. Replay is algorithmically independent for the admitted
Clifford profile, not an authenticity signature or formal implementation proof.
Logical quotas count specified work, not wall clock, memory or hardware fidelity.

## Experimental design
Use frozen qualified wheels (7caf237e), immutable seeds and raw artifacts.
Separate agreement with dense numerical oracles (tolerance 1e-9) from exact
signed Clifford comparison. Include balanced positive and negative cases,
invalid evidence, budgets and unsupported cases. Measure setup and query
together as well as separately; include conversion costs explicitly.
Do not compare cached queries against uncached queries without labelling.
CI hardware is shared; no dedicated-host or independent developer claims.

## Existing results and limitations
#666: 22 workflows, 49 jobs on exact head; main merge tree identical.
#667: 35 authored trials, no independent people/agents.
#668: 22,300 experimental records, overlapping differential subset;
GHZ vs dense Qiskit favored QContract, cached Stim won all 12 workloads.
#669: 1,024 signed queries, 1,100 finite non-Clifford cases, 25 authored
scenarios; initial basis preparation could cost ~104 ms.
#670 R01/R02: 12 workloads and 368,640 repeated method comparisons,
1,200 genuine Clifford+T predicate checks (imbalanced), 400 chains,
five standalone authored programs and 30 trivial deterministic repairs.
R03/R04: held-out chain/layered widths 16–1024; forward generator update
prototype; byte-identical experimental serializer; balanced magic-state
spectator and T transitions; remapped clean-subspace and tampered reports;
multi-claim bounded repair. Results not asserted until run completes.

## Related work and novelty review
See v0-scientific-foundations.md and parallel-programme.md for references.
Compare Quantum Hoare logic, QbC, QBricks, VOQC, Heisenberg-style logic,
stabilizer tools, and contract-based software engineering. Distinguish
proof by construction, deductive verification, formally verified
optimization and executable contract/evidence workflow. No novelty claim
without independent literature review. No claim of quantum advantage,
production readiness, or general superiority.

## Threats to validity and reproduction
Synthetic task selection, correlated seeds, limited gates/domains, shared
runner variance, numerical tolerance, authored code, dependency versions,
lack of hardware execution, external humans and autonomous agents. Retain
negative outcomes, counts and exact versions. Release rights/provenance,
dedicated host and external review remain open. This is an internal draft,
not a submission or completed scientific article.

## R05 applied project and comparative extension

A phase gadget implements the parity of two data wires by computing it into a clean workspace, applying T and uncomputing. Its reference applies T to the parity via a data-wire CNOT pair. On clean-workspace inputs these are the same logical action, but full-register strict equality is false: the workspace initial value matters. Test all clean columns of the independent dense operator; require cleanup and reference action separately, and report strict equality as a negative diagnostic. Wrong phase and dirty workspace mutations exercise two independent obligations. A bounded deterministic edit search illustrates repair, not autonomous agency. Batches of repeated named RelativeAction claims share a single reference digest; compare same per-claim quota and total cost with separate calls, including reference preparation. Do not generalize these repetitive benchmark workloads to arbitrary applications or claim new native cache functionality.

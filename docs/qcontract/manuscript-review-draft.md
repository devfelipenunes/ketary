# Quantum Contract-First: Bounded Verification and Replayable Evidence for Quantum Programs

Internal working manuscript, not submitted or independently reviewed.

## Abstract
Quantum programs may satisfy a measured output condition while violating a stronger mathematical specification. We investigate a Python contract-first workflow that represents ideal quantum programs and typed obligations separately, establishes bounded verdicts, and retains independently replayable evidence. A controlled GHZ mutation corpus illustrates the importance of specification sufficiency. A small physical IBM experiment demonstrates interoperability rather than hardware correctness or superiority. The research scope is static admitted circuits and explicit resource limits; broader expressivity, independent review and controlled-host performance remain open.

## Related work
Quantum Floyd–Hoare logic (Ying, 2011, https://doi.org/10.1145/2049706.2049708) establishes a foundation for reasoning about quantum programs. Qbricks (https://arxiv.org/abs/2003.05841) provides deductive verification of circuit-building programs with parametric specifications. MQT QCEC (https://github.com/munich-quantum-toolkit/qcec) addresses circuit equivalence. QContract explores a Python workflow with typed property-specific obligations and replayable evidence; novelty relative to these systems requires a full systematic comparison.

## Method
Let U denote the unitary of an admitted ideal circuit and A,B signed Pauli observables. Transition checks U† B U = A; a state-eigen condition checks B U|0…0> = U|0…0>. They are different obligations. A complete independent GHZ stabilizer set fixes the ideal GHZ state up to global phase, not the whole unitary. Immutable program and intent digests bind evidence to inputs, not publisher authenticity. Unsupported and exhausted obligations never authorize execution.

## Initial results
Exact-head #839 run 47654001109: 646 GHZ program cases, 458 changed zero-input states, 168 missed by single transition, 0 missed by complete stabilizer specification. Single-transition comparison with Qiskit Pauli oracle: 646 agreements (356 PASS, 290 FAIL). BV: 60 small secrets and 256 output-bit mutations detected. These are internal authored cases, not independent external review. Shared-runner timing evidence must not be treated as dedicated benchmark.

Physical run 47439751648 on ibm_fez, one job, 512 shots across four matched circuits. Z/X distribution deviations differed by arm, but corresponding circuits and layouts were identical. No SDK causal effect can be inferred. See research/qpu_ibm/first-physical-evidence-audit.md.

## Reproducibility and threats
Pin source, wheel, environment, seed and raw evidence. See #838 and #839; original artifact links are in their reports. The corpus is narrow and authored internally; exact ideal verification does not establish device behavior. Remaining work: literature review, proof audit, held-out applications, dedicated-host benchmarking, independent user studies and physical replication. Full manuscript and independent review are pending.

## Literature positioning — expanded review
Ying, *Floyd--Hoare logic for quantum programs*, ACM TOPLAS 33(6), 2011, https://doi.org/10.1145/2049706.2049708, provides partial and total correctness logic; QContract's typed static Pauli obligations are much narrower and do not replace that logic.
Chareton et al., *An Automated Deductive Verification Framework for Circuit-building Quantum Programs*, ESOP 2021, https://doi.org/10.1007/978-3-030-72019-3_6, separates circuit-building code and specification using deductive methods and parametric specifications. Consequently separation of intent and code is not itself a novel claim.
Peham, Burgholzer and Wille, *Equivalence Checking of Parameterized Quantum Circuits: Verifying the Compilation of Variational Quantum Algorithms*, https://arxiv.org/abs/2210.12166, and *Equivalence Checking of Quantum Circuits with the ZX-Calculus*, https://arxiv.org/abs/2208.12820, provide relevant comparison routes for equivalence checking. QContract's current exact residual checker is deliberately restricted; it cannot claim coverage superiority against these methods.
The defensible research hypothesis is that typed, bounded property contracts plus replayable evidence offer an ergonomic engineering workflow, not that we invented quantum verification. A matched empirical study against suitable existing tools, an independent proof audit and held-out usability tasks remain necessary.

## Additional internal evidence
Run 47845019601: 864 signed structured-T property instances on widths 1–3 (72 PASS, 792 FAIL) agree with an independent dense numerical conjugation oracle; four boundary checks pass. This is not a general non-Clifford algorithm result. IBM usage read-only run 47844725118 reports 2.0 seconds for the first physical job; remaining account quota is not established. No new physical submission. The 12-intent application portfolio is a proposed additional offline experiment until its CI completes.

## Results update and reproducibility map
Wave 2 run 47850432255, exact source 329f3cd6b1e1df263df147221b949ba77204de9f: 12 named semantic intents (including phase identities and small QFT, Toffoli, Grover and phase-estimation circuits), 24 positive/negative cases with agreement against dense references, three scope controls. The residual route exploits identical context and admitted remaining operations; the portfolio is not arbitrary non-Clifford verification. Source research/qpu_ibm/review_application_portfolio.py; artifact 16072507711. The 864-property matrix is separate, artifact 16073606242. Do not sum these into a count of distinct algorithms.
Architecture and first-use artifact 16073587005 reports 39 modules, 139 static edges, one method-local import cycle, 573224 installed bytes and passing core-only smoke. These are engineering measurements, not evidence of mathematical soundness or user adoption.
Reproduce from exact source with Python 3.12 and Qiskit 2.6.2: install packages/qcontract-core; run review_nonclifford.py, review_application_portfolio.py, qualify_defects.py and qualify_state_contracts.py in research/qpu_ibm. For architecture check use a separate clean dependency-free venv. Retain original artifacts; distinguish numerical dense oracle tolerance from exact arithmetic in the admitted verifier. Independent external review, dedicated-host performance, complete literature search and full manuscript remain open.

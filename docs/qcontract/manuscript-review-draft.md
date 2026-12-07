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

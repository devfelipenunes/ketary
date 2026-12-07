# Quantum Contract-First: Bounded Verification and Replayable Evidence for Quantum Programs

**Internal manuscript candidate v2 — not submitted, independently reviewed or a publication.** Authors and affiliations to be confirmed by the project owner. Evidence cutoff: 2026-12-07. The prior draft is retained as historical notes.

## Abstract

Quantum software tests can observe selected outcomes without establishing the mathematical properties required by an application. We present a bounded Python workflow that separates typed mathematical intent from immutable ideal circuits, checks admitted obligations, and retains evidence for independent recomputation. We study specification sufficiency, differential agreement, evidence-production cost and physical interoperability. On an authored GHZ mutation corpus of 646 programs, 458 changed the ideal zero-input state; a single transition missed 168 changes, while a complete GHZ stabilizer specification detected all 458. A structured Clifford+T matrix of 864 property instances and a portfolio of 24 positive/negative instances across 12 verification intents agree with independent numerical reference decisions. A single 512-shot matched Bell job establishes experimental device interoperability but not a causal hardware benefit. Findings apply only to admitted ideal semantics and tested workloads. Controlled-host replication, broader non-Clifford reasoning and independent review remain open.

## 1. Introduction

A circuit implementation and its intended mathematical behavior are separate objects. A successful execution, a plausible histogram or equivalence to another implementation does not necessarily establish a requirement unless the observation or reference is sufficiently strong. The Quantum Contract-First (QCF) methodology asks a developer to record the intended property, input scope, phase convention and allowed variation before writing the circuit, then reject unresolved required obligations. QContract implements a bounded form of this workflow without requiring a new programming language. The Python core is independently installable; optional adapters and research profiles are separate.

Research questions:
- RQ1: How does changing the specification alter defect detection when the verifier is held fixed?
- RQ2: Can the admitted decisions and independently recomputed evidence agree with separate mathematical references under positive, negative and unsupported controls?
- RQ3: What additional classical cost is associated with producing and replaying evidence for matched obligations?
- RQ4: Can the verified ideal program be exported and executed on physical infrastructure without conflating ideal verification and hardware fidelity?

This paper makes no claim to have invented contract-based quantum verification, formal proof systems or quantum circuit equivalence. Ergonomics and productivity benefits are hypotheses, not established results.

## 2. Related work and positioning

| System / method | Principal scope | Relevant distinction |
|---|---|---|
| Quantum Floyd–Hoare logic [1] | Partial and total correctness of quantum programs | QCF's current static ideal Pauli obligations are narrower than general program logic |
| Qbricks [2] | Deductive circuit-building verification using parametric path-sums and automated proof obligations | Separation of code and specification already exists; compare specification expressivity and human effort |
| QWIRE / SQIR / VOQC [3,4] | Formal circuit semantics and verified compilation/optimization in Coq | QContract's current bounded producer/replay and empirical checks are not a replacement for mechanized proof of implementation |
| Qafny [5] | Quantum program proof system and translation to Dafny for automated verification | Broader program reasoning than the current local Alpha; compare proof workflow and specification effort |
| ZX-based and parameterized equivalence checking [6,7] | Circuit equivalence, including symbolic parameters in supported cases | QContract can verify narrower named properties; bounded residual equivalence is not general equivalence checking |
| AutoQ 2.0 [8] | Automated verification of quantum programs | Relevant to future matched expressivity and automation evaluation |

This is a targeted primary-source review, not an exhaustive systematic search. Inclusion criteria are relevance to specification, automated verification, circuit equivalence or proof/verification workflow. A future comparison should choose the nearest supported obligation in each tool, use identical inputs and report unsupported cases; do not compare unlike verification tasks as if equivalent. The possible contribution is the engineering integration of a bounded typed specification workflow, fail-closed authorization and portable replay evidence within ordinary Python. Independent novelty assessment is required.

## 3. Mathematical scope

For a width-n static ideal unitary U and Hermitian signed Pauli observables A and B, the Transition obligation is U† B U = A. The equality holds for every input state. The StateEigen obligation is B U|0^n> = U|0^n>, requiring a +1 eigenstate only for the declared zero input. These predicates cannot be substituted for each other.

**Specification sufficiency (GHZ).** For n≥2 let G0=X⊗n and Gi=Z0 Zi for 1≤i<n. Every state satisfying Gi|ψ>=|ψ> for all i≥1 is supported only on |0^n> and |1^n>: all measured computational-basis bits must equal bit zero. Write |ψ>=a|0^n>+b|1^n>. G0 interchanges those basis vectors, so its +1 eigencondition gives a=b. Normalization implies |a|=1/√2. Therefore the joint +1 eigenspace is one dimensional and specifies the ideal GHZ state up to global phase. It does not specify the action on any other input or establish noisy device-state fidelity. A single transition can leave distinct states unconstrained.

**Clifford route.** Conjugation by Clifford operations maps signed Pauli operators to signed Pauli operators. For a sequence of admitted gates, successive exact signed-Pauli updates can evaluate an all-input equality; a zero-input eigencondition reduces to the action of the resulting Pauli on |0^n>. The producer and separate replay implementation are designed to recompute these bounded decisions. Their correctness still depends on admission, gate semantics, sign conventions and implementation correctness.

**Structured non-Clifford route.** For an ideal sequence consisting of a contiguous diagonal T/T† block bracketed by Clifford sections, phase exponents on each wire can be accumulated modulo eight. An odd multiple of π/4 rotates an X/Y component into a non-Pauli linear combination; an even multiple maps it to a signed Pauli. Z and identity components commute with the diagonal phase. Under the admitted single-block profile, subsequent Clifford conjugation preserves the distinction between a single Pauli and a nontrivial combination. Separated T blocks are not covered by this decision route.

**Bounded residual equivalence.** When two circuits have identical prefix and suffix, cancellation of those common unitary factors reduces equivalence up to scalar phase to the residual circuits. The current route admits diagonal phase residues or Clifford residues and rejects general mixed residues and strict global-phase obligations. A verification of an admitted local rewrite in a larger non-Clifford circuit is not verification of arbitrary non-Clifford equivalence.

These arguments explain the intended mathematics; they are not a mechanized proof linking every runtime line to its semantics. Reviewer should inspect models, admission, producer, replay and negative controls separately.

## 4. Workflow, evidence and trust

The developer declares a typed ContractIR independent of ProgramIR, including ordered named claims and resource scope. Immutable circuit and contract digests bind evidence to the intended objects. The bound workflow returns per-claim PASS, FAIL, UNSUPPORTED or INCONCLUSIVE; only established required obligations and appropriate evidence authorize checked execution. A valid replay may establish a FAIL verdict, which must not authorize execution. An evidence digest verifies identity/integrity, not provenance or publisher authenticity. Logical quotas bound modeled work, not OS memory or wall-clock deadlines. The local SDK does not sandbox untrusted Python, attest external binaries, or establish device noise behavior.

The Alpha uses the frozen reviewed local wheel. Beta.1 and Beta.2 are separately staged research wheels, not promoted runtime or stable public APIs. The Beta compatibility experiment removes a method-local import edge while retaining wrapper signatures, typed claims and serialization. See current-profile.md and beta-wave3-installed-interface.md.

## 5. Evaluation design

We report separate experiments rather than combining overlapping cases. GHZ mutants are generated by bounded deterministic gate edits and deduplicated by program identity. Statevector equivalence up to global phase classifies zero-input changes; a separate Qiskit Pauli oracle evaluates the single transition. The structured-T matrix enumerates signed Pauli obligations across bounded small circuits and checks dense numerical conjugation with explicit tolerance. The 12-intent portfolio checks ideal unitary or Pauli reference decisions and deliberately includes scoped local identities as well as small algorithm circuits. The BV corpus checks expected output bits and ancilla state. Neither the authored programs nor their test oracles constitute independent human evaluation.

For performance, the initial shared-runner benchmark interleaves repeated operations and reports verification, replay, export and prepared comparisons separately. A prepared Stim query omits setup; an evidence-producing QContract call performs different work. Dedicated-host measurements and independent sessions are preregistered but not yet collected.

For physical interoperability, one job compares separately constructed but identical logical and ISA Bell circuits in each measurement basis. We report descriptive parity, total variation (TV) and uncertainty, not hardware superiority. Shots are not independent job replications.

## 6. Results

| Experiment | Observations | Interpretation |
|---|---|---|
| GHZ mutation | 646 programs, 458 changed zero-input states; single transition detected 290/458, complete stabilizer set 458/458 | Specification sufficiency, not arbitrary fault detection |
| Single transition | 356 PASS, 290 FAIL; 646 agreements with Pauli oracle | Bounded agreement |
| Bernstein–Vazirani | 60 secrets, 256 output mutants detected | Small admitted Clifford output contracts |
| Structured-T | 864 cases; 72 PASS, 792 FAIL; zero disagreements; four boundary controls | Small single-block property matrix |
| Semantic portfolio | 12 named intents, 24 cases; 12 PASS/12 FAIL; three boundary controls | Local identities and small algorithms, not 12 general algorithms |
| Beta compatibility | 12 research lanes + 6 installations + 1 compatibility comparison all passed | Internal candidate engineering qualification |

The single transition detected 63.32% of changed zero-input states in this corpus; the complete specification detected 100%. The improvement is from strengthening the requirement, not a new detector engine. The changed-state labels are not a universal definition of algorithm defects. The 864 and 24 cases are different experiments, not counts of distinct algorithms.

### 6.1 Exploratory performance

For transparency use the initial recorded shared Linux CI head 002479e00a0ca24e2646ff1e20a73a9460ddef6b (run 47651979933; the overall workflow had a separate local-runtime dependency failure, while this benchmark artifact was produced). At 2 wires, median Qiskit Pauli 56.035 µs, QContract portable 93.952 µs, replay 48.684 µs. At 64 wires: 344.300, 442.588 and 283.218 µs respectively, with a 268-byte certificate in the tested profile. At 64 wires portable verification costs about 28.5% more than the Pauli comparison, and separate replay is about 17.7% lower in this run. These are not equal-work comparisons or guaranteed speedups. The dedicated runner smoke in #850 and variable-matrix smoke in #857 are engineering readiness checks, not controlled performance evidence.

### 6.2 Physical pilot

IBM Fez, job dc9k1ig6hquc73a66vk0, four 128-shot PUBs (512 shots). Z parity: baseline 113/128, verified arm 125/128; X parity: baseline 122/128, verified arm 125/128. TV to ideal: Z 0.1171875 vs 0.0234375; X 0.078125 vs 0.0234375. Identical ISA and layout within each basis mean that differences cannot be attributed to the SDK. Wilson intervals and exploratory Fisher tests in first-physical-evidence-audit.md assume independent shots and are not preregistered job-level inference. The single job consumed 2 seconds according to authenticated usage; the separate read-only instance query reported 598 seconds remaining at that observation. No additional physical job has been submitted.

The integrated offline replication preflight in #857 passed for three proposed Bell jobs, GHZ 3/5 and BV (six proposed jobs, 2,816 shots). This is not physical replication. A real calibration snapshot, fresh quota check, confirmed credential rotation and explicit job budget are required before submission.

## 7. Threats to validity

Internal validity: authored mutations may favor the selected predicates; the numerical reference has finite tolerance; the producer and replay share assumptions and data models. Construct validity: state preparation, unitary equivalence, measured parity, portability and full algorithm correctness differ. External validity: widths, gates and application families are bounded; arbitrary angles, noise and dynamic programs are not established by these experiments. Benchmark validity: CI hosts are shared, calls perform different work, and setup may dominate; RSS includes common initialization. Physical validity: one job, identical ISA and no independent device replication. Usability: no external participant results. Scientific novelty: targeted review is not exhaustive; other systems have broader or mechanized capabilities. Security: hashes are not signatures, and trusted local execution is not a hostile-code sandbox.

## 8. Reproducibility and next gates

Use the exact source and artifact manifest (review-evidence-index.md, integrated via #857), original scripts and pinned Python 3.12/Qiskit 2.6.2; benchmark smoke also uses Stim 1.15.0. Recompute the physical statistics from the retained evidence JSON without IBM credentials. Record expired artifacts rather than inventing replacement data. Original CI artifacts and source hashes are the primary evidence; archive availability is not guaranteed.

Complete a controlled dedicated-host benchmark campaign, independently review mathematical semantics and evidence checking, conduct held-out developer evaluation, and run a separately approved physical replication campaign. Release identity and publication remain separate decisions.

## 9. Conclusion

The evidence supports a functioning bounded contract-first workflow and shows the practical importance of specification sufficiency in an authored corpus. It does not establish superiority over existing quantum verification tools, unrestricted quantum correctness or better hardware fidelity. Independent review and wider empirical evaluation are the appropriate next steps.

## References (primary-source links)

1. M. Ying, Floyd--Hoare logic for quantum programs (2011). https://doi.org/10.1145/2049706.2049708
2. C. Chareton et al., An Automated Deductive Verification Framework for Circuit-building Quantum Programs (2021); preprint https://arxiv.org/abs/2003.05841 and full article https://pmc.ncbi.nlm.nih.gov/articles/PMC7984546/
3. J. Paykin, R. Rand, S. Zdancewic, QWIRE: A Core Language for Quantum Circuits, POPL 2017. https://doi.org/10.1145/3009837.3009894
4. K. Hietala et al., A Verified Optimizer for Quantum Circuits (2021). https://arxiv.org/abs/1912.02250
5. L. Li et al., Qafny: A Quantum-Program Verifier (ECOOP 2024). https://doi.org/10.4230/LIPIcs.ECOOP.2024.24
6. T. Peham, L. Burgholzer, R. Wille, Equivalence Checking of Quantum Circuits with the ZX-Calculus (2022). https://arxiv.org/abs/2208.12820
7. T. Peham, L. Burgholzer, R. Wille, Equivalence Checking of Parameterized Quantum Circuits (2023). https://doi.org/10.1145/3566097.3567932
8. Y.-F. Chen, K.-M. Chung, M.-H. Hsieh, W.-J. Huang, O. Lengál, J.-A. Lin, W.-L. Tsai, AutoQ 2.0: From Verification of Quantum Circuits to Verification of Quantum Programs (2025). https://doi.org/10.1007/978-3-031-90660-2_5

Bibliographic metadata and final author list must be checked before submission. No venue or publication claimed.

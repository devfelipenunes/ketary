# QContract — scientific foundations and research-to-engineering roadmap

Research and architecture review, 2026-11-29. Companion to the closed
[60-delivery V0 roadmap](v0-roadmap.md), not an alternative backlog.
Owner direction: ambitious community contribution, production-grade
engineering, ordinary Python only. An internal Rust kernel is an
implementation detail, not another user-facing language.
Do not claim novelty, quantum advantage, general scalability or production
readiness before appropriate evidence and independent scrutiny.

## 1. Historical lessons, with primary references

IBM's Quantum Experience (2016) preceded Qiskit 0.1 (March 2017).
OpenQASM appeared in 2017; the transpiler and Terra/Aer/Ignis/Aqua in
2018; provider abstraction in 2019; Runtime and dynamic circuits in 2021;
the stable SDK 1.0 in 2024. Hardware access, modularity, practical workloads
and an open ecosystem came before the stable API. The 2024 Qiskit paper
explains extended circuits, multiple abstraction levels, retargetability
and quantum-classical workflows. QContract should analogously start
from a real pain point (specifying and maintaining mathematical intent),
not a list of every competitor feature. References H1, H2, H3.

Cirq's 2022 stable release followed several years of device-aware Python
framework evolution with community meetings and actual experiments.
PennyLane's 2018 paper established differentiable hybrid computation as
its recognizable niche. Quipper (2013) emphasized high-level abstractions
and automated bookkeeping for realistic algorithms. Selinger's QPL
(2004) grounded programs in superoperator semantics; Silq (2020) showed
how a type system and uncomputation address quantum-specific safety.
Use these ideas through conventional Python classes, functions and
validation. Do not copy a language syntax or introduce a DSL. H4–H8.

## 2. Mathematical specification before implementation

Let H_n = (C^2) tensor n; basis indices are little endian in the SDK.
For a static program of gates U_1,...,U_m, its ideal meaning is
U(P)=U_m ... U_1. A density operator rho is positive semidefinite and
trace one. Unitary execution is rho -> U rho U†. Born probabilities
are Tr(M rho), for effects 0 <= M <= I. General completely positive
trace-preserving maps have Kraus representation E(rho)=sum K_j rho K_j†,
sum K_j† K_j=I. Their adjoint acts on observables as
E*(B)=sum K_j† B K_j. Measurement branches are trace-nonincreasing;
a zero-probability branch has no normalized conditional state.
These equations are future channel semantics, not a claim V0 implements
general channels or dynamic programs. References M1–M3.

V0 exact domains (retain current distinctions):
- Transition: U† B U = A, equality of signed Pauli operators on all inputs.
- StateEigen: B U|0^n> = U|0^n>, a zero-input property.
- CleanInput: (I-P) U P = 0, with P projecting onto clean ancilla inputs.
- RelativeAction: U P = exp(i phi) V P, coherent action on clean subspace.
- Equivalent: U = V or U = exp(i phi) V, explicit phase policy.
- Separable: pure output state has Schmidt rank one across a given cut.
- ZBranch: exact unnormalized probability and post-branch expectation.
- SumTransition: U† B U = A for finite rational Pauli sums.
- NoiseAfter: specified finite Pauli channel after admitted Clifford circuit.
- Correctable: finite Pauli error-set criterion for supplied stabilizer code.
  Knill–Laflamme P E_i† E_j P = c_ij P; not physical recovery or fault tolerance.

Algebra: signed Pauli group, binary symplectic form over GF(2),
Clifford conjugation, stabilizer generators and independence, phase
bookkeeping. Clifford+T amplitudes lie in Z[1/sqrt(2),i]; real Hermitian
expectations for this gate alphabet admit exact dyadic Q(sqrt(2))
representations. General rotations may require algebraic extension,
symbolic assumptions or explicit certified error intervals. Floating-point
values and sampled observations never silently become exact proofs.
Reference M4–M7.

A quantum Hoare judgment with effects A,B can be phrased for a
trace-preserving map E as Tr(A rho) <= Tr(B E(rho)) for all rho,
equivalently A <= E*(B). This inequality is not the existing Transition
equality. Partial correctness for trace-nonincreasing programs requires
a termination-aware formulation. Quantum weakest preconditions,
Floyd–Hoare logic and QbC provide rigorous foundations; implementing
the existing ten contracts is not implementing their general calculi.
Use a sound rule subset before considering broader proofs. M2, M3, F1.

### Two small composition theorems to formalize in W07

1. If U† B U = A and V† C V = B on the same mapped wires, then
   (VU)† C (VU) = U†(V† C V)U = A. No inference from unrelated
   zero-input StateEigen claims.
2. If P is a clean-subspace projector, U P = exp(i alpha) U_ref P,
   V P = exp(i beta) V_ref P and U_ref maps P into P, then
   VU P = exp(i(alpha+beta)) V_ref U_ref P. The intermediate
   subspace condition is essential; remove it as a negative control.
   This is a rule proposal with an algebraic proof sketch, not an
   already implemented or machine-checked theorem.

A further useful result: equality of conjugation for the 2n Pauli
generators X_i,Z_i implies unitary equivalence up to global phase,
because the relative unitary commutes with a basis of the full
matrix algebra. Not every smaller property set suffices; a contract
can intentionally specify less than complete equivalence. Distinguish
property coverage, completeness for a specified semantics, and empirical
mutation sensitivity.

## 3. Scaling is a portfolio, not a qubit-count contest

| Mathematical method | What it buys | Limitation / evidence requirement |
|---|---|---|
| Dense statevector | General ideal small static circuits | 2^n complex amplitudes; preflight full working set, compare independently |
| Sparse basis state | Low support, e.g. phase GHZ | Support can explode even at low entanglement; no silent pruning |
| Binary symplectic / stabilizer tableau | Clifford verification and sampling without dense vectors | Width, gate and phase correctness; multiword parity at <=64; Stim external baseline |
| Heisenberg / Pauli propagation | Target a requested observable, not whole state | Branching can grow exponentially with non-Clifford complexity |
| Clifford+T decomposition / stabilizer rank | Near-Clifford numerical or exact strategies as applicable | Bravyi–Gosset includes approximation tasks; do not call approximate sampling exact proof |
| DAG / decision diagrams | Share redundant substructures | Worst-case exponential growth; bounded nodes and independent replay |
| MPS / tensor networks | Low bond dimension and suitable topology | Entanglement and contraction order determine cost; expose truncation error |
| ZX-calculus | Graphical transformations and equivalence | Rule scope, scalar/global-phase semantics and checked proof trace |
| Phase polynomials / reversible affine maps | Simplify restricted CNOT+phase subcircuits | Not arbitrary Clifford+T; prove admission and rewrite semantics |

Aaronson–Gottesman (2004) and Gidney's Stim (2021) are crucial for
large Clifford systems; Bravyi–Gosset (2016) and Vidal (2003) clarify
why non-Clifford complexity and entanglement matter more than a single
width number. MQT QCEC already orchestrates complementary equivalence
engines, including decision diagrams, simulation and ZX. PyZX already
provides diagrammatic optimization and validation. Avoid claiming that
adaptive verification, large stabilizer widths or ZX are novel. References
S1–S6. Reuse or integrate established libraries when their guarantees
and licensing match; build a custom kernel only when it measurably
advances a QContract-specific capability.

Baseline inspected: #563 merged after 33 successful workflows,
direct packed verifier bridge; native packed path still 64 wires.
#564 and #565 individually green, unmerged at review; #566 core and
Alpha green, general workflow in progress. #566 proposes 1024-wire
IR and bounded sparse numerical execution, not general 1024-wire exact
verification. See its scalability addendum; integrate and qualify
combined tree before changing public support claims.

## 4. Where QContract could contribute something new

Research question RQ1: Can a contract-directed verifier select cheaper
exact strategies by using the requested property and its declared scope,
rather than verifying an entire unitary when that is unnecessary?
Hypothesis: higher conclusive coverage at matched preparation/query
budgets, or lower time/memory for equal guarantees. Compare against
existing QContract routes, independent dense/stabilizer references,
MQT QCEC only for matched equivalence tasks. Include sparse, high-support
Clifford, near-Clifford and adversarial workloads. Never count a
heuristic result as an exact verdict.

RQ2: Can portable intent + independently checkable transformation
evidence make quantum subroutine reuse and refactoring safer?
Hypothesis: fewer incorrect accepted mutations at comparable specification
effort; evidence can be replayed outside the producing process. Compare
against conventional Qiskit tests, property tests and equivalence
checking at equivalent property strength. Include under-specified
contracts, semantically allowed variants, phase errors, ancilla leakage,
and unsupported/budget cases. A full equivalence check is not an unfair
baseline for a weaker property. Test independently specified requirements.
References F1–F4.

RQ3: Can frozen contracts help developers and AI agents converge on
correct implementations without weakening the requirement?
Hypothesis: higher independently adjudicated task success or lower
repair effort. Existing #165/#462 protocol: matched A/B/C arms,
randomized tasks, fixed tools/model and budgets, report failures and
missing runs. Actual agents and external developers; no fabricated
participants. Compare to Qiskit tests and QContract non-contract-first
workflow. Report small pilot limitations.

RQ4 (post-V0 research unless explicitly promoted): Can contract evidence
support logical fault-tolerant software engineering? Verify logical
Pauli action, code-space preservation and recovery criteria; connect
to code/decoder and resource estimates. Never confuse ideal logical
correctness, finite error-set correction and physical error rates.

These are hypotheses, not statements of novelty. Literature comparison
must identify closest competing techniques, matched guarantees and
actual advances. Publish negative findings and stop experiments that
do not justify engineering complexity.

## 5. Research-to-roadmap crosswalk (no additional parallel backlog)

| ID | Existing delivery | Concrete artifact and acceptance |
|---|---|---|
| FND01 | W01.03–05 | ADR and literature map; exact claims and non-goals reviewed; current baseline evidence reconciled |
| FND02 | W03.01, W04.01–04 | Mathematical semantics document for eight gates/ten families, canonical width/wire/phase/reference identity; independent matrices and invalid cases |
| FND03 | W05.01–04, scalability S01–04 | Route capability/cost model, multiword Clifford prototype, matched cost and coverage, no false determinate verdicts; 128/256/512/1024 structured and random Clifford tests |
| FND04 | W05.05, W12.05 | Exact parameter binding boundary; arbitrary angles, channel and symbolic extensions are explicit research feasibility |
| FND05 | W06.01–05 | Versioned report and evidence checker; validity vs unavailable vs exhausted; tamper controls, no claim all routes produce succinct proof certificates |
| FND06 | W07.01–05 | Prove scoped composition rules and local rewrite invariants, test negative assumptions, replay transformation trace with phase and wire maps |
| FND07 | W08.01–05 | Multi-backend resource admission, optimized dense/sparse/stabilizer execution as qualified profiles; compare external oracles; OpenQASM subset round trip |
| FND08 | W10.01–05 | Predeclared RQ1/RQ2 evaluation; external corpus, matched workloads/guarantees; raw data, environment, losses and exclusions |
| FND09 | W09, W11 | RQ3 pilot and verified reusable modules; external feedback, Python-only API, examples and contribution process |
| FND10 | W12, S05 | Release candidate evidence audit, runtime reliability, supply-chain review, explicit support profile and owner approval; scientific artifact publication plan |

Proposed research target: a 1024-wire Clifford verification profile,
not a 1024-wire arbitrary statevector. Require at least five structured
families (GHZ, graph, random Clifford, inverse pairs, logical-code
fixtures) and seeded small independent dense controls, phase mutants,
budget exhaustion, and external stabilizer comparison at width. Publish
real coverage including unresolved cases. Multiword routing and verifier
migration must preserve <=64 results. Exact 128+ non-Clifford is a
stretch/feasibility target until measured, not an unconditional release
claim. Tensor networks, general dynamic channels and fault-tolerance
research are post-V0 unless scope change is explicitly approved.

## 6. Closed scientific and production gates

Gate A — semantics and architecture: FND01/02; approve one authoritative
Python ProgramIR; prove scoped composition on paper; no duplicate runtime.
Gate B — implementation: FND03–07; independent oracles, installed wheel
parity, versioned evidence, explicit resource admission. No release if
known false exact verdicts. New paths may be qualified for narrower scope
than research targets, with explicit owner-reviewed release decision.
Gate C — evaluation: FND08/09; freeze tasks before running, independent
review, comparable outputs, >=30 external circuit instances over >=5
families per W10, 10 matched agent blocks and five external developers
per W11 (recruitment pending). Report uncertainty and all failures.
Gate D — production: FND10; clean installs, measured memory/latency on
dedicated hardware, cancellation/timeout, concurrency and fault injection,
dependency/license/security/provenance audit. Keep hardware/physical
guarantees separate. If hardware or reviewers unavailable, no claim that
those gates passed. Public RC only after owner approves.
Gate E — community: release reproducible benchmark artifacts, examples,
limitations, citation metadata (CITATION.cff), contribution and security
guidance. Invite independent replication, accept issue reports and
upstream improvements. Scientific manuscript follows evidence, not hype.

Scope lock: keep the existing 60 deliveries and S01–S05 crosswalk; this
document enriches their acceptance criteria. Do not start a perpetual
research program as a V0 blocker. New features require an explicit
scope decision, replacement/deferral and measurable acceptance. Distinguish
V0 supported experimental release from later production readiness. No
language, DSL, hardware platform, full Qiskit parity or universal solver.

See [Lean 4 feasibility](v0-lean-feasibility.md) for a five-item, optional research pilot on formal mathematical assurance, scoped certificate-checker soundness, and direct prior art (QEDIA, DeepMind QuantumComputation, Physlib and Lean-QEC). It refines existing FND02/03/05/06/08 and W04–W07/W10; no language or mandatory runtime dependency is introduced and no theorem has yet been checked in QContract.

The [second scientific gap review](v0-scientific-gap-review.md) adds G01–G09 as acceptance refinements to existing W/FND work: guarantee taxonomy, contract-guided compilation, specification quality, hierarchical resource summaries, abstract interpretation, diagnostics, trust chain, logical fault tolerance and independent external evaluation. Research feasibility does not silently expand the closed V0 release scope.

## 7. Primary bibliography (reviewed 2026-11-29)

History and programming:
- H1 IBM, Qiskit history: https://www.ibm.com/quantum/qiskit/history
- H2 Javadi-Abhari et al., Quantum computing with Qiskit (2024): https://arxiv.org/abs/2405.08810
- H3 Cross et al., OpenQASM 3 (2022): https://doi.org/10.1145/3505636
- H4 Google, Cirq Turns 1.0 (2022): https://opensource.googleblog.com/2022/07/Cirq-Turns-1.0.html
- H5 Bergholm et al., PennyLane (2018): https://arxiv.org/abs/1811.04968
- H6 Green et al., Quipper (2013): https://arxiv.org/abs/1304.3390
- H7 Selinger, Towards a quantum programming language (2004): https://doi.org/10.1017/S0960129504004256
- H8 Bichsel et al., Silq (2020): https://doi.org/10.1145/3385412.3386007

Mathematics and semantics:
- M1 Ying, Foundations of Quantum Programming: https://www.sciencedirect.com/book/monograph/9780128023068/foundations-of-quantum-programming
- M2 D'Hondt and Panangaden, Quantum weakest preconditions (2006): https://doi.org/10.1017/S0960129506005251
- M3 Ying, Floyd–Hoare logic for quantum programs (2011): https://doi.org/10.1145/2049706.2049708
- M4 Aaronson and Gottesman (2004): https://doi.org/10.1103/PhysRevA.70.052328
- M5 Kliuchnikov, Maslov and Mosca, exact Clifford+T synthesis (single-qubit theorem, 2013): https://www.microsoft.com/en-us/research/publication/fast-and-efficient-exact-synthesis-of-single-qubit-unitaries-generated-by-clifford-and-t-gates/
- M6 Knill and Laflamme, Theory of quantum error-correcting codes (1997): https://doi.org/10.1103/PhysRevA.55.900
- M7 Selinger (H7), superoperator semantics; the exact gate matrices and ring closure must be independently derived in the QContract specification.

Scalability:
- S1 Aaronson–Gottesman (M4).
- S2 Gidney, Stim (2021): https://doi.org/10.22331/q-2021-07-06-497
- S3 Bravyi and Gosset (2016): https://doi.org/10.1103/PhysRevLett.116.250501
- S4 Vidal (2003): https://doi.org/10.1103/PhysRevLett.91.147902
- S5 MQT QCEC equivalence checker documentation: https://mqt.readthedocs.io/projects/qcec/en/stable/equivalence_checking.html
- S6 Coecke/Duncan and subsequent ZX-calculus literature: https://zxcalculus.com/publications ; PyZX publication: https://cgi.cse.unsw.edu.au/~eptcs/paper.cgi?QPL2019.14.pdf=

Verification, testing and benchmarks:
- F1 Quantum Correctness by Construction (2025): https://doi.org/10.1145/3720433
- F2 Hietala et al., A Verified Optimizer for Quantum Circuits (2021): https://rand.cs.uchicago.edu/publication/hietala-2021-verified/
- F3 MorphQ (2023): https://ieeexplore.ieee.org/document/10172716/
- F4 Testing and Debugging Quantum Programs: The Road to 2030 (2025): https://doi.org/10.1145/3715106
- F5 Nation et al., Benchpress (2025): https://www.nature.com/articles/s43588-025-00792-y

Reading depth: official history, abstracts, bibliographic records and
selected accessible documentation were reviewed; this is not a complete
formal literature review, peer review or novelty assessment. Full paper
derivation/reproduction and current license review remain work-package
acceptance requirements. Do not copy code without attribution/license review.

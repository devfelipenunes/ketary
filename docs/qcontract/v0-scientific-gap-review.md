# QContract — second scientific gap review and prioritized research options

2026-11-29. Companion to v0-roadmap.md, v0-scientific-foundations.md and
v0-lean-feasibility.md. No new user-facing language. Ordinary Python only.
Do not treat this as another competing delivery backlog. Each item below
maps to existing W/FND gates; proposed P1/P2 research does not block V0
without an explicit owner-approved scope change. Research claims require
reproduction, not just references. The aim is a useful, credible SDK and
a falsifiable contribution rather than feature count.

## 1. Semantic guarantee taxonomy and approximate contracts (G01)

Exact equality is not enough to cover ordinary rotations, truncation,
optimization and noisy hardware. Conversely, an approximate numerical
result is not an exact proof. Define disjoint profiles:

- Exact symbolic/algebraic: equality or refutation under the admitted
  mathematical model. Retain PASS/FAIL/INCONCLUSIVE/UNSUPPORTED.
- Certified bounded: verified upper/lower bounds on a named metric,
  explicit assumptions, arithmetic error and tolerance. For a bound
  interval [L,U] and permitted error eps: PASS if U <= eps, FAIL if
  L > eps, otherwise INCONCLUSIVE. Unsupported remains separate.
- Statistical: named estimator, confidence level, sample assumptions,
  uncertainty and multiple-comparison policy. Never map a statistical
  non-rejection to exact equality.
- Hardware observations and estimates: separately identified target,
  calibration/provenance and time; no ideal-to-physical inference.

For a Hermitian difference D=U†BU-A, its operator norm bounds the
worst-case absolute expectation difference on density states. Composition:
if ||U†BU-A|| <= e1 and ||V†CV-B|| <= e2, then
||(VU)†C(VU)-A|| <= e1+e2 by unitary invariance and the triangle
inequality. Formalize hypotheses, mapped wires and norms. Other metrics
need their own rule. Diamond norm for channel differences is not the
same as state trace distance or empirical fidelity. Do not compute
unqualified estimates and label them certified. Small rigorous interval
or algebraic bounds first; arbitrary channels and symbolic rotations
are separate research feasibility.

V0 acceptance (W04/W06/W07): typed guarantee kind and metric, distinct
scope and replay status, reject unqualified claims; preserve exact
legacy verdicts. Small certified approximation experiment only if
independent oracle and interval rounding are available. General
approximation engine post-V0. Reference A1, A2.

## 2. Contract-guided compilation with explicit semantic freedom (G02)

Traditional exact equivalence remains the default. A property-preserving
implementation can change behavior outside the declared contract.
Provide two modes: semantic equivalence and explicitly authorized
contract refinement. The latter is NOT a substitute for arbitrary
equivalence and cannot be used to silently weaken a requirement.
Bind the original frozen contract and all intermediate assumptions.
Optimize T-count, two-qubit gates, depth, peak live ancillas or other
specified objective; preserve full required behavior where specified.
Propose a minimal candidate set of proven local rules and compare
against Qiskit, Quartz, VOQC, MQT QCEC at matched semantic strength.
Prove rules in Lean pilot if appropriate; use translation validation
when full pass proof unavailable. Unknown rejects checked compilation.

V0 W07/FND06: exact rewrite trace, final identity, explicit semantic
mode, negative examples where local properties do not imply equivalence.
Property-guided search is an RQ1/RQ2 experiment, not unconditional
release scope. Reference A3, A4.

## 3. Contract quality, consistency and semantic coverage (G03)

A correct circuit can satisfy a weak or vacuous contract. Add quality
checks for inconsistent requirements, redundant obligations, allowed
variants and mutants that escape. Compare properties on the intended
input space. For signed Pauli stabilizers, test commuting independent
generators, impossible sign combinations, rank and code-space
dimension; no general satisfiability claim. For unitary transition
generators, a full X_i/Z_i set can establish equivalence up to global
phase; a smaller set is not automatically complete. Mutation score
alone does not prove completeness. Report unknown and equivalent
mutants separately, use independent oracle and frozen requirements.
Do not generate the reference contract from the same buggy output.

V0 W04/W06/W10: analyze existing #555 quality experiment, one
domain-scoped checker, mutation controls and specification review
in examples. Compare real bugs from Bugs4Q, Qolumbina and Quantum
Testing in the Wild, with inclusion/exclusion and license provenance.
Reference A5–A8.

## 4. Hierarchical components and resource contracts (G04)

Google Qualtran's Bloqs and hierarchical call graph already model
subroutines and logical resources without flattening all gates.
Microsoft QDK estimates physical costs using explicit hardware and
error-correction assumptions. Do not reproduce these entire systems.
Study a reusable QContract Python component with typed wire signature,
input assumptions, output guarantees, adjoint where qualified,
reference implementation and logical resource summary. Bind summary
and contract to exact decomposition/version. Reject recursive/cyclic
dependencies without a proved bound. Check summary validity before
using in compositions; flatten small controls to compare.

Distinguish exact logical gate counts/depth/width from model-dependent
physical qubit, runtime and failure estimates. A resource contract
(e.g. T-count <= limit) is not mathematical functional correctness.
V0 W03/W07/W10: logical counts, depth definition, bounded subroutine
composition and reproducible summary; compare against Qualtran and
export or adapt where useful. Symbolic hierarchical estimates and
physical estimates are feasibility/post-V0. References A9/A10.

## 5. Abstract interpretation, symbolic parameters and SMT (G05)

A Python API need not be a new language to use formal abstractions
internally. Qafny uses type-guided separation logic, symQV uses symbolic
execution and QBricks uses deductive reasoning with Why3/SMT. QCEC has
symbolic parameterized circuit equivalence; recent parameterized
verification work addresses families generated by varying input size.
These are different problems: bind a finite parameter, prove for all
angles, or prove for all register sizes. Never equate sampling parameter
values with universal proof. An abstract domain may track definite
basis values, clean ancilla state or known support; joins and transfer
functions need soundness conditions. Unknown must not yield PASS.

V0 W04/W05: explicit instantiated-parameter admission, static diagnostics
and supported-domain checks. One local conservative abstraction pilot
only if it improves existing verification and does not duplicate Lean.
Universal size/angle families, SMT solver orchestration and full
quantum-classical control post-V0. References A11–A14.

## 6. Quantum debugging and actual developer pain (G06)

LintQ, Bugs4Q and research on real Qiskit Algorithms tests demonstrate
practical errors outside ideal gate algebra. Add structured diagnostics:
source location, first invalid precondition, domain, witness when
available, route and exhausted resource. For a failed contract, a
counterexample is not necessarily the root cause. Test semantic mutants
and permitted rewrites, phase errors, wrong endian/mapping, wrong
measurement observable, omitted uncompute and mismatched reference
digest. Provide a bounded local reproduction/minimization procedure
that preserves the same independent failing property where possible;
do not promise arbitrary automatic repair. Compare debugging task
success and time against baseline Qiskit tests.

V0 W06/W09/W10: diagnostics in existing report and real held-out
defects; pytest workflow and reproducible examples. Linting entire
arbitrary Python source is outside scope. Reference A5–A8, A15.

## 7. Trust chain and cross-SDK validation (G07)

Verification should attach to immutable source and compiled identities.
Define evidence schema, canonical decoder, toolchain version, semantic
profile, assumptions, claim, route, result and replay status. Separate
mathematical soundness, integrity, provenance and authenticity. A hash
is not a signature or a proof. Establish untrusted input bounds before
allocation, avoid pickle/eval, and test decoder/tampering. Use Lean
pilot only for scoped theorem/checker assurance, with explicit unproved
translation/FFI/compiler trust boundaries. Reuse established oracles,
not only our own producer; compare deterministic operations, randomized
metamorphic relations and statistical outcomes with appropriate metrics.
QDiff (2026 preprint) explores semantics-preserving transformations
for differential testing of quantum stacks; it is a relevant reference
not an independently replicated result.

V0 W06/W08/W10/W12: shared evidence schema, fail-closed replay,
cross-SDK admission/round-trip corpus, resource tests, provenance
and regression CI; no unqualified proof-carrying claim. Reference A4,
A16 and v0-lean-feasibility.md.

## 8. Logical fault tolerance and hardware path (G08)

Existing Correctable proves a finite supplied stabilizer/error-set
criterion; it does not prove a particular recovery circuit, decoder,
threshold or physical fidelity. For later research, connect logical
operators and clean code-space preservation to syndrome extraction,
measurement and correction, resource estimates and actual hardware
observations. Distinguish code-space mathematical proof from noise
model and empirical results. Integrate external QEC/estimation tools
where useful. V0 retain finite error-set semantics, capability
negotiation and explicit backend limitations. No full QEC stack,
general dynamic circuit semantics, physical simulator or threshold
claim. Reference A9/A10 and prior scientific foundations.

## 9. Evaluation independent of our own examples (G09)

Use Benchpress for SDK construction/manipulation/compilation, MQT Bench
and QASMBench for circuits, Bugs4Q for known defects and Qolumbina
(2026 preprint, reports 40 test-ready scalable programs) for testing
subjects. Evaluate QTestBench (2026 preprint) methodology for independent
LLM test adjudication. Before admission, freeze pinned corpus version,
license, exact source, property, scope, expected answer/oracle and
resource budget. Keep unsupported and timeout denominators; report
matched guarantees, overhead, worst cases, false determinate verdicts,
mutation results and confidence intervals where justified. Do not treat
our own test suite or an agent's answer as ground truth. Report both
success and failure, no cherry-picked benchmark speedup.

W10/W11 retain existing external corpus and actual pilot criteria,
with these corpus choices subject to license and admission. No external
participants or dedicated-host results fabricated. Reference A6/A7/A17/A18.

## 10. Roadmap decision and order

| ID | Map | Priority and acceptance scope |
|---|---|---|
| G01 | W04,W06,W07 | P0 guarantee taxonomy; certified bound experiment P1 |
| G02 | W07,FND06 | P0 checked exact passes; contract-guided optimization P1 experiment |
| G03 | W04,W06,W10 | P0 scoped contract quality and independent mutants |
| G04 | W03,W07,W10 | P0 basic logical resource accounting; hierarchical symbolic summaries P1 |
| G05 | W04,W05 | P0 instantiated admission; abstract/symbolic research P2 |
| G06 | W06,W09,W10 | P0 structured evidence/diagnostics; bounded minimization P1 |
| G07 | W06,W08,W10,W12 | P0 trust chain, parser, differential and resource tests |
| G08 | W08,W12 | P0 preserve existing limited semantics; broad QEC/hardware research P2 |
| G09 | W10,W11 | P0 independent evaluation protocol; execute existing pilot gates |

First: consolidate current code, canonical core and all-domain lowering;
then resource profiles, evidence and checked compilation. Next: independent
corpus, documentation and pilot. Lean feasibility can run separately,
without making Python release depend on a proof assistant. G01–G09
refine existing work packages; do not expand the 60-delivery V0 into
unbounded research. Owner approval required for new release obligations.
No production claim until operational qualification, controlled measurements
and explicit supported profiles. The hypotheses of the first research
review remain; no assertion of novelty from these ideas alone.

Status at this review: exact heads #564, #565 and #566 all report completed
successful workflows; none merged at inspection. They modify overlapping
core workflow, so integrate and qualify combined tree before claiming
combined behavior. This review is documentation only.

## Primary references and limitations

A1 Kliesch and Roth, Theory of Quantum System Certification:
https://doi.org/10.1103/PRXQUANTUM.2.010201
A2 On the query complexity of unitary channel certification:
https://www.nature.com/articles/s41534-025-01135-5
A3 Quartz compiler: https://github.com/quantum-compiler/quartz
A4 MQT QCEC: https://github.com/munich-quantum-toolkit/qcec
A5 Testing and Debugging Quantum Programs: The Road to 2030:
https://doi.org/10.1145/3715106
A6 Bugs4Q: https://www.sciencedirect.com/science/article/pii/S0164121223002005
A7 Qolumbina: https://arxiv.org/abs/2607.02029
A8 Quantum Testing in the Wild: https://ieeexplore.ieee.org/document/10992535
A9 Qualtran: https://quantumai.google/qualtran ;
https://qualtran.readthedocs.io/en/latest/resource_counting/call_graph.html
A10 Microsoft resource estimator:
https://learn.microsoft.com/en-us/azure/quantum/intro-to-resource-estimation
A11 Qafny: https://arxiv.org/abs/2211.06411
A12 symQV: https://arxiv.org/abs/2212.02267
A13 QBricks: https://qbricks.github.io/
A14 Parameterized Verification of Quantum Circuits:
https://arxiv.org/abs/2511.19897 ; QCEC parameterized support in A4.
A15 LintQ: https://doi.org/10.1145/3660802
A16 QDiff: https://arxiv.org/abs/2611.08220
A17 Benchpress: https://www.nature.com/articles/s43588-025-00792-y
A18 QTestBench: https://arxiv.org/abs/2610.13811

Review depth: official documentation, abstracts and accessible source
descriptions. No full reproduction, benchmark execution, new theorem
check or runtime modification in this review. Assess licenses and pin
versions before reuse. Full-paper replication and independent review
remain acceptance work, not completed evidence.

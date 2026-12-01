# QContract V0 — closed product, architecture and adoption roadmap

Decision proposal, 2026-11-29. Not a release or a completed implementation.
Product V0 means the first public, supported experimental SDK release
(proposed version 0.1.0a4; final version, namespace and publication require
owner approval). Current 0.1.0a3 is a local verification Alpha.
This document governs the proposed new release scope; it does not erase
the historical Alpha master roadmap, 121-delivery register or open evidence
requirements. Map existing tasks to the IDs below rather than duplicate issues.

## Scientific foundation and scalability qualification

The owner has requested scientific contribution and production-oriented
scalability. Read the [scientific foundations and research-to-engineering
crosswalk](v0-scientific-foundations.md) for the historical/primary references,
formal semantic requirements, scoped composition theorems, falsifiable
research questions, external comparison methods and production gates.
Its FND01–FND10 entries refine W01–W12; they are not duplicate work packages.
The scalability work proposed in #566 separates representation, sparse
execution, exact verification and hardware profiles. No general qubit-count
claim or production status follows from a structured demonstration.
Python remains the only user-facing programming language.

See [Lean 4 feasibility](v0-lean-feasibility.md) for a five-item, optional research pilot on formal mathematical assurance, scoped certificate-checker soundness, and direct prior art (QEDIA, DeepMind QuantumComputation, Physlib and Lean-QEC). It refines existing FND02/03/05/06/08 and W04–W07/W10; no language or mandatory runtime dependency is introduced and no theorem has yet been checked in QContract.

The [second scientific gap review](v0-scientific-gap-review.md) adds G01–G09 as acceptance refinements to existing W/FND work: guarantee taxonomy, contract-guided compilation, specification quality, hierarchical resource summaries, abstract interpretation, diagnostics, trust chain, logical fault tolerance and independent external evaluation. Research feasibility does not silently expand the closed V0 release scope.

The [research and API improvement register](v0-research-register.md) tracks P01–P12, experiment acceptance, iterative stop criteria and candidate evidence, synchronized with the Notion project. It refines the closed V0 scope rather than creating competing release requirements.

## 1. Product thesis and strategic boundary

Build an independent quantum software engineering SDK written for ordinary Python:
specify mathematical intent, author a program, type-check, lower, verify,
compile, execute and retain evidence. The primary differentiator is a
contract-driven lifecycle, not a new gate catalog or claim of universal
formal verification. Users should be able to start without Qiskit and migrate
existing Qiskit circuits without rewriting their workflow. Qiskit becomes an
optional adapter and execution route, not the authoritative model for new
QContract programs. Python is the only user-facing programming language, now and in the product direction: no new language, embedded DSL, parser, custom grammar, or syntax. Use ordinary Python classes, functions, type hints, dataclasses and standard control flow. JSON is a serialization format for data and evidence, not a programming language. Rust may remain an internal implementation detail of existing mathematical kernels; no developer needs to write Rust. This changes the prior Alpha architecture deliberately;
approve an ADR before migration. Never create two authoritative representations.

Initial audiences: quantum developers writing reusable subroutines, research
teams reviewing circuit transformations, and developers/agents generating
circuits that must meet independently fixed mathematical intent.
Beachhead: verified ideal unitary Clifford+T development and verified
compilation of a bounded subset, with execution and interoperable workflows.
Long-term aim: a serious general-purpose Qiskit competitor. V0 is NOT full
Qiskit parity, universal symbolic proof, arbitrary hardware support or a
claim of novelty or superiority. Publish precise capabilities.

## 2. Starting evidence and reuse

Main after #556 (1d0d0cbdadf7ae88c63fd5241f7571aa6195bdc8):
- Installed local Alpha, ten exact contract families, 25 authored application
  workloads and 157 primary scenarios; #552/#556 integrated.
- Native Rust and Python routes: tableau, Pauli propagation, Heisenberg,
  plain and phase-weighted DAG, domain-specialized checks. Preserve exact
  four-way verdicts, source binding and disjoint work budgets.
- Read alpha/api.py, candidate28.py, qualified30.py, qualified31.py, native9.py,
  stage_alpha.py, alpha/qualify.py and docs/qcontract/reference.md.
  Observed gaps: width erased by Pauli masks; mutable external circuit
  model at entry; partial replay; no portable plan schema; report summaries
  omit diagnostic data; manually configured preparation policy; generated
  runtime via AST extraction/import rewriting (32 selected modules).
- #557 policy coverage, #558 sampled RSS, #559 agent-record audit reported
  successful independent CI; remain unmerged at planning inspection.
  Audit artifacts and integrate combined tree before promoting results.
- The historical SDK has Circuit/Result/Observable, fluent gates, numerical
  checks, sweeps and optional dynamic Aer execution. It also relies on
  Qiskit as circuit source. Inventory reusable pure algorithms, mathematical
  helpers, tests and execution adapters; do not merge two overlapping public Python APIs or
  copy legacy semantics into the exact core without differential evidence.
- #35 release, #258 integration, #507 comparison, #100 dedicated host,
  #165/#462 independent study remain canonical. #460 atlas and #510/#511
  research are not automatic feature commitments.

## 3. Competitive research and design consequences

| Reference | Established capability | Design consequence for V0 |
|---|---|---|
| Qiskit SDK, transpiler, primitives | Circuit model, DAG passes, sampling/expectation, interoperability | Own canonical IR; thin import/export adapter; local execution interface; pass validity |
| Cirq | Device-aware circuits and simulation/noise protocols | Explicit backend capability negotiation; unsupported is not silently approximated |
| PennyLane/Catalyst | Hybrid tracing, parameterization, autodiff and MLIR/QIR lowering | First-class typed parameter binding; separate hybrid extensions after V0 |
| Q# | Quantum-specific types, operations, adjoint/controlled | Typed wire roles and subroutines; bounded checked adjoint/control semantics |
| Silq | Static types and safe automatic uncomputation | Explicit clean ancilla obligations and verified compute/uncompute; no automatic general uncomputation claim |
| TKET | Pass composition and predicates | Pre/postconditions of transformations and verification-aware optimization |
| SQIR/VOQC | Small formal IR and verified optimizer | Minimal mathematically specified core IR; independently check local rewrite rules |
| MQT QCEC | Multiple complementary equivalence engines | Portfolio routing; matched equivalence evaluation, not a single-engine winner |
| QBricks / QbC | Deductive verification and pre/post refinement | Separate requirement from implementation; sound bounded composition rules |
| QuCheck | Property-based quantum testing | Mutants, generated inputs and independent oracles; combine testing with exact checks |
| OpenQASM 3 / QIR | Interoperability, classical control and compiler targets | OpenQASM subset round-trip V0; QIR feasibility only, no LLVM stack required |
| MQT Bench / Benchpress | External circuit corpora and SDK metrics | Pinned external corpus with provenance, comparable workload and unsupported coverage |
| PyPA / PyPI | Wheels, standard build metadata, trusted publication | One-command installation, tested wheels, reproducible release evidence |

Sources (primary documentation and research, consulted 2026-11-29):
- https://qiskit.qotlabs.org/docs/api/qiskit/index
- https://quantum.cloud.ibm.com/docs/en/api/qiskit/transpiler
- https://quantum.cloud.ibm.com/docs/en/qiskit/primitives
- https://quantumai.google/cirq/start/intro
- https://docs.pennylane.ai/en/stable/
- https://docs.pennylane.ai/projects/catalyst/en/latest/dev/architecture.html
- https://learn.microsoft.com/azure/quantum/qsharp-overview
- https://learn.microsoft.com/en-us/azure/quantum/user-guide/language/expressions/functorapplication
- https://doi.org/10.1145/3385412.3386007 (Silq)
- https://docs.quantinuum.com/tket/user-guide/examples/circuit_compilation/compilation_example.html
- https://github.com/inQWIRE/SQIR (VOQC/SQIR)
- https://mqt.readthedocs.io/projects/qcec/en/stable/
- https://qbricks.github.io/
- https://doi.org/10.1145/3720433 (QbC)
- https://arxiv.org/abs/2503.22641 (QuCheck)
- https://openqasm.com/versions/3.0/index.html
- https://github.com/qir-alliance/qir-spec
- https://github.com/munich-quantum-toolkit/bench
- https://github.com/Qiskit/benchpress
- https://www.nature.com/articles/s43588-025-00792-y
- https://github.com/Qiskit/mcp-servers (agent integrations already exist)
- https://packaging.python.org/en/latest/guides/tool-recommendations/
- https://docs.pypi.org/publishing/publishing-to-pypi/

No novelty claim based on feature lists. A useful contribution to evaluate is
a single workflow joining portable independent intent, typed circuit IR,
exact scoped contracts, verified transformations, reproducible evidence and
safe agent repair across backends. Competitors can also implement parts of
this workflow. Measure the combined value before claiming differentiation.

## 4. Target architecture and Python API

Logical package boundaries (names provisional):
```
Ordinary Python API / serialized contract data / CLI
                      |
          typed ProgramIR + ContractIR
                      |
        validation + immutable snapshots
          /                         \
     proof obligations          compiler passes
          |                         |
     exact portfolio          transformation evidence
          |                         |
     reports + replay  <----  final program identity
                      |
            verified execution policy
                      |
     local reference backend | optional adapters
```
Core runtime: Python domain model, IR, validation, orchestration; Rust
mathematical kernels behind a narrow typed boundary. No import of Qiskit
in core-only environment. Separate research and independent checker.
No mandatory MLIR/LLVM, cloud SDK or external LLM. Use a single logical
gate semantics registry shared by IR validation and lowering; independent
oracle must not reuse its computational implementation.

ProgramIR v1: immutable ordered ops, explicit width and wire indices,
canonical gate IDs, typed parameters and named modules, source locations
as nonsemantic metadata. Stable canonical digest binds schema and semantic
version, qubit order, phase policy and operations. Distinguish circuit identity
from compiled artifact identity and backend mapping. V0 supports ideal
static unitary core and terminal measurement in execution profile. Bound
size and validate before allocation. Avoid arbitrary Python evaluation in
serialized input. Unsupported OpenQASM constructs get typed diagnostics.

ContractIR v1: explicit scope (all inputs, zero input, clean subspace,
finite code/error set, etc.), width, wire roles, observable and rational
coefficient types, phase policy, requirements/guarantees, immutable named
IDs, resource policy separate from mathematical identity. Versioned safe JSON,
closed vocabulary, duplicate/unknown-field rejection, rational limits,
canonical encoding and schema migration. Reference contracts bind actual
reference program digests, not file paths alone. No implicit coercion from
sampled estimates to exact claims. Existing tuple masks receive compatibility
adapter/deprecation policy; do not silently reinterpret legacy masks.

Python API V0: ordinary Python classes and functions, with native type hints,
explicit typed wire registers, reusable Python functions for subroutines,
composition, normal Python loops at construction time, explicit compute/uncompute,
adjoint and controlled operations only where lowering is exact and qualified.
Use standard exceptions, IDE autocomplete and a single idiomatic public API.
No custom syntax, embedded DSL, source-language parser, or separate programming
language, including after V0. Internal typed models validate quantum semantics;
they are not a new Python type system. Serialized JSON supports persistence and
interoperability only. Symbolic quantifier logic and automatic uncomputation
are separate mathematical research questions, not language projects.

Illustrative ordinary Python API (NOT implemented or frozen):
```python
# requirements file, independently reviewed
intent = Plan((
    zero_input("X correlation", stabilizes="XX"),
    zero_input("Z correlation", stabilizes="ZZ"),
))  # existing named-contract pattern; width-safe model proposed
# implementation file
program = Program(2)
program.h(0)
program.cx(0, 1)
# verifier/runner
report = verify(program, intent)
report.require()
artifact = compile_checked(program, target="local", intent=intent)
result = run_checked(artifact, intent=intent, shots=1024)
```
Specify, build, verify, compile, reverify, execute, inspect. A source proof
does not automatically apply after transformations. Execution policy checks
final digest and relevant contract scope; a hardware run cannot inherit an
ideal proof as a physical fidelity guarantee. Measurements are runtime data,
not proof evidence.

## 5. Closed delivery plan: 12 packages, 60 deliverables

All items below are release scope unless explicitly marked feasibility
or bounded. Every item requires a linked PR/commit, tests or review evidence,
limitations and acceptance. Reuse existing issues and tests. Priority P0
blocks release; P1 must meet its scoped acceptance or be explicitly removed
by owner-reviewed change control before RC. No ad hoc feature expansion.

### W01 — baseline and product decision (P0)
- [ ] W01.01 Reconcile #557–559 and #556 with exact CI and raw artifacts; qualify combined tree; close only superseded verified candidates.
- [ ] W01.02 Reconcile old 121-delivery register and audit's 20 IDs against these 60 items, preserving pending gates.
- [ ] W01.03 ADR: own authoritative ProgramIR, optional Qiskit, ordinary Python API only; inventory historical SDK reuse and risks.
- [ ] W01.04 Define capability profiles, public API allowlist, supported Python/OS matrix, compatibility policy and explicit non-goals.
- [ ] W01.05 Baseline reproducible correctness, performance, coverage and onboarding metrics; freeze reference fixtures before changes.
Exit: owner-approved ADR, evidence ledger and scope freeze; no product rewrite until parity plan.

### W02 — independent architecture and packaging layout (P0)
- [ ] W02.01 Move staged runtime into canonical source layout incrementally; keep historical lab as regression corpus.
- [ ] W02.02 Isolate Rust FFI, exact arithmetic, route orchestration and independent checker; remove mandatory legacy/Qiskit imports from core.
- [ ] W02.03 Define typed internal op/snapshot interfaces and narrow kernel protocol; avoid duplicate semantic implementations.
- [ ] W02.04 Introduce deterministic builds from canonical sources, native ABI checks, explicit optional extras and import graph audit.
- [ ] W02.05 Differential wheel parity for all ten families and existing 25 applications through migration; no silent semantic changes.
Exit: install/import/author/verify Bell with core-only wheel in clean environment without Qiskit installed; matched legacy regression suite green.

### W03 — ProgramIR and Python circuit API (P0)
- [ ] W03.01 Formalize ideal static unitary semantics, wire order, phase, domain limits, exact gate definitions and ProgramIR version.
- [ ] W03.02 Implement immutable program/builder with width-safe typed qubits/registers and validation of arity, aliasing and resource bounds.
- [ ] W03.03 Typed module/subroutine parameters, explicit wire mapping, composition and bounded repetition; provenance/source locations.
- [ ] W03.04 Exact adjoint, limited controlled operations, explicit ancilla scopes and compute/uncompute; reject unsupported lowerings.
- [ ] W03.05 Canonical serialization, digest, deterministic ordering and migration tests; construction, import and deserialization parity.
Exit: small independent dense/analytic references, round trips, adversarial inputs and module composition with no external SDK required.

### W04 — Python contract API and typed models (P0)
- [ ] W04.01 Fix width-erasure risk in Pauli labels and indexed terms; preserve declared widths in new typed observables; explicit migration.
- [ ] W04.02 Define ContractIR data schema and semantic domains for all ten existing families, exact rational constants and stable IDs.
- [ ] W04.03 Versioned bounded JSON read/write/validate (no code eval), schema docs, canonical hashing, duplicate/unknown/type rejection.
- [ ] W04.04 Separate requirements/guarantees, program/reference binding and resource policy; independently freeze intent.
- [ ] W04.05 Named plans, type hints, IDE help, readable structured errors and safe unsupported/inconclusive semantics; compatibility shims.
Exit: every supported family round-trips without semantic loss, invalid width/phase rejected, immutable requirement digest cannot change silently.

### W05 — mathematical engines and resource control (P0)
- [ ] W05.01 Analyze #557 data and choose policy using structure, T count, support, width, query volume and explicit preparation costs.
- [ ] W05.02 Add conservative deterministic adaptive portfolio with user override, no hidden budget borrowing; compare fixed policies.
- [ ] W05.03 Account separately for preprocessing, state building, query work, term/node/coefficient caps and process limits; expose actual vs reserved work when available.
- [ ] W05.04 Improve exact non-Clifford coverage via existing DAG/propagation, cancellation/cone/factorization only where justified; random and held-out controls.
- [ ] W05.05 Bound parameter binding: explicit typed finite exact Clifford+T-compatible angles / instantiated programs only. Universal arbitrary symbolic proof remains research feasibility (W12).
Exit: no wrong determinate verdict in frozen corpus; no regression in previously conclusive cases at same policy/cost; report all unresolved. Target recover all six original high-budget phase-GHZ non-decisions under separately stated preparation cap; if not met, disclose and review release gate rather than falsify result.

### W06 — trusted evidence and diagnostics (P0)
- [ ] W06.01 Version portable evidence/report envelope binding ProgramIR, ContractIR, schema, engine, phase, policy, budgets and verdict.
- [ ] W06.02 Independent checker for replayable Transition/StateEigen routes and explicit validity/unavailable/exhausted distinction; fail closed.
- [ ] W06.03 For other families, independent small reference/recomputation with scoped verdict; declare portable replay availability per family, no blanket certificate claim.
- [ ] W06.04 Structured issue codes, attempts, witness/counterexample where available, source context and recovery guidance; no root-cause claim.
- [ ] W06.05 Fuzz and tamper tests: malformed schemas, wrong widths, wrong source/contract hashes, resource exhaustion, incorrect witnesses and phase.
Exit: every required PASS has a versioned report and declared evidence strength; supported replay rejects tampering; non-replayable families cannot be advertised as independently certified.

### W07 — verified composition and compilation (P0)
- [ ] W07.01 Define sound rules for bounded all-input observable composition, explicit matching intermediate observables, wire maps and preconditions.
- [ ] W07.02 Module interfaces and clean-subspace checks; verify assembled program when local obligations insufficient; no arbitrary Hoare inference.
- [ ] W07.03 Pass interface with pre/postconditions, deterministic pass trace, resource metrics and immutable input/output IDs.
- [ ] W07.04 Implement only qualified exact local simplifications (inverse cancellation, identity removal, compatible phase rules), compare strict/modulo phase and preserve semantics.
- [ ] W07.05 Reverify after rewrite/lowering; reject equivalence unknown in checked mode; demonstrate admitted gate basis and limited target mapping.
Exit: positive rewrites, semantic mutants and mismatched assumptions tested; every checked compiled artifact has final identity binding; no approximation without explicit separate policy.

### W08 — execution and interoperability (P0)
- [ ] W08.01 Local bounded reference execution backend (statevector, declared memory cap) and terminal measurement sampling; deterministic seed and result types.
- [ ] W08.02 Common execution protocol for sampling and expectation, explicit backend capabilities, typed unsupported errors, no conflation of numerical execution and exact verification.
- [ ] W08.03 Qiskit optional bidirectional adapter for admitted static subset, phase/endianness/parameter policies; optional execution adapter, not core dependency.
- [ ] W08.04 OpenQASM 3 documented static subset import/export with exact round-trip tests and explicit unsupported construct rejection. QIR export design feasibility only.
- [ ] W08.05 Verified execution policy checks compiled digest and intent; local end-to-end demonstrations; hardware adapter interface, no real device required for V0.
Exit: user can author, verify, compile and sample locally without Qiskit, and migrate a supported Qiskit/OpenQASM circuit without semantics drift.

### W09 — developer experience and project lifecycle (P1)
- [ ] W09.01 CLI init/check/verify/run/explain/export with versioned machine-readable output, stable documented exit policy and resource limits.
- [ ] W09.02 pytest integration and minimal CI template: freeze requirements, verify changes, reject unresolved required checks, export report.
- [ ] W09.03 Documentation site or clean versioned static docs (tutorial/how-to/reference/explanation), install guide, troubleshooting and migration guide.
- [ ] W09.04 Three complete reusable projects: Bell/GHZ resource, clean-ancilla arithmetic/phase gadget, verified rewrite and execution; existing 25 as qualified reference corpus.
- [ ] W09.05 Test first-use on fresh machines without maintainer intervention; fix friction, examples executed against release wheels.
Exit: independent user can install and reach first verified program using docs, not a private chat. CLI is safe for declarative inputs; arbitrary Python is not a sandbox.

### W10 — competitive evaluation and scientific contribution (P0)
- [ ] W10.01 Freeze matched benchmark manifests: versions, seeds, workload, guarantee strength, output ownership, host/affinity and budgets.
- [ ] W10.02 Reuse #554 historical execution benchmarks and #558 profiling pilot; add direct verification (Qiskit numeric/stabilizer, MQT QCEC equivalent scope; QuCheck property tests where comparable).
- [ ] W10.03 Pinned MQT Bench admitted subset (target >=30 independent circuit instances across >=5 families) plus Benchpress construction/manipulation subset; report excluded and unsupported cases.
- [ ] W10.04 Controlled hardware #100, repeated isolated trials, p50/p95/raw samples, sampled RSS/limitations, coverage and non-decisions. No speed claim if controlled host unavailable.
- [ ] W10.05 Reproducible public comparison report with losses, equal-scope controls and evidence strength; contribution matrix vs QbC/QBricks/VOQC/QCEC/QuCheck.
Exit: no wrong determinate results in external corpus, public manifest/raw artifacts and reproducible methodology; dedicated-host unavailable => no comparative speed claim; owner reviews residual performance risk before RC.

### W11 — adoption and agents (P1)
- [ ] W11.01 Read-only agent schema/interface for describe/validate/verify/explain, frozen intent ID and typed results; reuse CLI/ContractIR, no separate language or DSL.
- [ ] W11.02 Integrate #559 audit; independent reviewer freezes held-out tasks, equal tools and budgets, separate A/B/C agent arms (#165/#462).
- [ ] W11.03 Run actual formative pilot: proposed 10 matched agent task blocks (30 trials) and 5 external developers, retain failures and timing; no synthetic results.
- [ ] W11.04 Onboard pilots via migration guide, docs, issue templates, contributing guide and example repositories; invite quantum research/software communities.
- [ ] W11.05 Capture feedback and repair top blockers; publish anonymized aggregate metrics with consent. MCP adapter feasibility, not release dependency if CLI/schema sufficient.
Exit: actual independent pilot, at least 4/5 users complete installation/first verification without maintainer editing, no unresolved critical onboarding issue. Small samples are formative, not adoption proof or statistically significant productivity evidence.

### W12 — release engineering, governance and post-V0 boundary (P0)
- [ ] W12.01 Name/namespace/license and dependency review, security policy, contribution/governance, changelog, versioning; obtain owner approval.
- [ ] W12.02 Clean supported wheel install with one command (no manual dependency hunting), native portability matrix, dependency audit, SBOM and artifact provenance.
- [ ] W12.03 Freeze RC; exact-head CI all required jobs, installed tests, independent negative controls, no unresolved P0 defects; verify merged tree and release artifacts.
- [ ] W12.04 Release dry-run (local or test index only with authorization), docs/version parity, rollback/yank plan; publish publicly only after explicit owner approval.
- [ ] W12.05 Record decision/limits and post-V0 research backlog: arbitrary symbolic rotations, dynamic mid-circuit measurement/control, general CPTP, autodiff/QML, QIR lowering, full hardware targets, general proof calculus. No custom language or DSL is planned.
Exit: signed-off release checklist, reproducible artifacts and documentation; no tag/upload/marketing claims without approval.

See [V0 acceptance ledger](v0-acceptance-ledger.md) for the evidence-based 60-item closure assessment. The original checklist below/above remains the scope definition; the ledger tracks scoped verification and outstanding acceptance.

## 6. Dependencies and parallel implementation waves

Wave 0: W01 (baseline, decision, scope freeze).
Wave 1: W02 + W03 + W04 in parallel once shared IR/contract interfaces frozen;
W05 profiling and W10 benchmark protocol can start independently.
Wave 2: W05 + W06 + W07, using frozen IR and contract semantics. W08 local
backend/adapter work follows W03; checked execution follows W06/W07.
Wave 3: W09 + W10 + W11, using integrated SDK and candidate docs.
Wave 4: W12 RC/qualification/release. Governance and packaging can start
earlier. Do not merge competing changes to same workflow in parallel without
combined-tree CI. Every wave has an explicit exit; no indefinite rounds.

Old audit crosswalk: M01–02 -> W05; M03 -> W05.05/W12.05;
M04 -> W07; M05 -> W08 terminal execution / W12.05 dynamic/channels;
L01–04 -> W03/W04; C01–04 -> W06; A01–03 -> W02/W12;
A04 -> W10; I01–03 -> W11. Existing 121 register: A -> W01/W02/W12,
D -> W03/W04/W06/W07/W08, T -> W09, B -> W05/W10/W11,
C/M -> W02/W06/W10/W12. Preserve each unresolved acceptance criterion.

## 7. Release scorecard (proposed targets, NOT achieved)

| Metric | V0 gate/target |
|---|---|
| Mathematical soundness | zero incorrect determinate verdicts in frozen authored + external corpus; not proof of global correctness |
| Existing regression | 10 families and 25 workloads preserved, all platform gates |
| Independence | clean install/import/core workflow with no Qiskit |
| Interoperability | exact static subset round trips, unsupported cases explicit |
| Evidence | every result has stable semantic IDs and evidence scope; supported replay tamper tests pass |
| Non-Clifford | recover six high-budget structured misses at stated preparation cap, no coverage regressions at matched cost; review remaining risk |
| Runtime | explicit memory/time bounds for local execution and no implicit cloud calls |
| First use | target median <=10 min and >=4/5 formative external users complete |
| Agent pilot | 10 matched blocks/30 trials, all failures included; compare independent correctness, time/tokens/repairs; no preordained win |
| Benchmark | >=30 external admitted instances, >=5 families; raw runs/versions/exclusions; no general performance claim |
| Distribution | one-command clean install on declared platforms (initially CPython 3.12, Linux x86_64, Windows x86_64, macOS ARM64); additional versions require evidence |
| Release | exact RC and integrated tree qualification, security/license checks, owner approval |

Adoption metrics after release: qualified downloads (not bots/CI), users
completing first verified workflow, repeat project use, external issues/PRs,
migration success and maintainers' response burden. Opt-in only; no telemetry
required for core. Goals are learning and retention, not GitHub stars.
No real-world adoption can be guaranteed by the release checklist.

## 8. Explicit non-goals to stop scope creep

No universal Qiskit parity, provider cloud platform, proprietary QPU,
full compiler stack, general symbolic theorem prover, dynamic quantum
channels or autonomous arbitrary code execution in V0. No arbitrary
rotation approximations advertised as exact; finite parameter binding is
not universal proof. No extra 50 demo algorithms, custom language or syntax variants,
standalone IDE or MCP server before core quality. No general speed claims
from shared CI. Treat additional research as post-V0 unless a concrete
release-blocking defect demands change.

Any new requirement must replace or extend scope by explicit owner decision
with dependency, test, delivery and release-risk impact. Once all gates are
satisfied, stop development of V0 features and ship the approved RC.

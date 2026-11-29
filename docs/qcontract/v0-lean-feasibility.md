# Lean 4 feasibility — mathematical assurance for QContract

Research decision proposal, 2026-11-29. Crosswalk: W04/W05/W06/W07/W10,
FND02/FND03/FND05/FND06/FND08 and RQ1/RQ2/RQ3. This is a bounded
investigation, not a new product language or a formal verification claim.
All user-facing programming remains ordinary Python. Lean is an optional
development/research tool, not a required dependency of the Python SDK V0.

## Prior art and decision

Lean 4 is an interactive proof assistant whose small kernel checks proof
terms in dependent type theory. Mathlib supplies mathematical definitions
and theorems. Physlib/QuantumInfo (PhysLean and Lean-QuantumInfo merged in
March 2026) and inQWIRE Quantumlib.lean supply quantum mathematical
foundations. Assess actual completed theorems, licenses, axioms, compatible
versions and build costs, not aspirational README features.

QEDIA (2026-10-13 preprint) mechanizes quantum Hoare logic with classical
variables and proves partial/total correctness soundness; reports verified
QFT, phase estimation and other programs. Google DeepMind's QuantumComputation
library and 2026-11-06 preprint Discovering formally verified quantum
programs with AI combine formal specifications, correctness and costs for
agent discovery. This is direct prior art for RQ3. Lean-QEC and QECert
are relevant to later error-correction research. Lean-Quantum and MerLean
demonstrate formalization and AI-assisted formalization. None of these
preprints is assumed independently replicated.

Decision: investigate a small, reusable verified certificate/checker
interface for a scoped Python circuit and contract workflow, rather than
reimplementing quantum mathematics, full quantum Hoare logic or every
engine. Explore upstream contributions. An independent Lean model is an
oracle, not another authoritative runtime representation.

## Three assurance levels

A: theorem checked by Lean over a mathematical model. Exact hypotheses and
semantics matter; this does not prove Python/Rust implementation correctness.
B: formally proved certificate-checker soundness, e.g. check(program,
claim, certificate) = true implies the specified property holds. The
producer may be untrusted; decoding, wire/phase conventions, input binding
and execution/compiler trust remain explicit.
C: verified implementation refinement from concrete packed/multiword
kernels to the mathematical model. A much larger research goal, not implied
by A or B.

V0 investigates A and one scoped B path. Do not promote existing exact
PASS results to Lean-certified just because a related theorem exists.
Numerical execution never becomes exact proof evidence. Physical hardware
correctness is outside these ideal mathematical claims.

## Candidate certificate path

Bind typed ProgramIR and ContractIR, canonical schema/version, program
and reference digests, width, bit order, semantic domain, phase rules
and resource policy. Start only with Clifford Transition: U† B U = A.
Producer emits an ordered Pauli-conjugation trace or compact witness, not
arbitrary executable Lean source. Independent checker validates each gate
action, sign and initial/final identity. Prove acceptance implies the
declared transition under formal gate semantics; prove refutation
separately if supported. Trace cost may be O(gates × mask width), so
compare with current replay rather than assume faster execution. Later
consider compressed composition witnesses and multiword masks.

The parser/decoder and FFI/compiler are not covered by an algebraic
theorem unless explicitly included. Digest binding is traceability,
not semantic equality proof. Record theorem IDs, toolchain, scope and
replay outcomes: verified / invalid / unavailable / resource exhausted.
Retain the four-way mathematical verdict separately from replay status.

## Closed feasibility pilot

- LEAN01 (FND02, W03.01/W04): compare Mathlib, Physlib, Quantumlib.lean
  and QuantumComputation at pinned compatible versions. Record licenses,
  build/axiom audit and available lemmas. Choose minimal dependencies
  and freeze statements before proof search.
- LEAN02 (FND06, W07.01): prove Transition composition:
  U† B U = A, V† C V = B imply (VU)† C(VU) = A.
  State concrete wire/domain assumptions. Prove local adjoint
  cancellation for admitted unitary gates. Abstract algebra alone is
  not proof of packed gate semantics.
- LEAN03 (FND02/FND03, W05): connect signed Pauli/bitvector representation
  to independent complex-matrix semantics for H, S, Sdg, X, Z, CX.
  Check Y signs, conjugation direction, control/target order, embedding
  and negative controls. T does not map every Pauli to a single Pauli.
- LEAN04 (FND05, W06): prototype bounded Clifford Transition certificate
  checker; prove soundness and bind a trusted fixture from QContract IR
  through decoding. Test changed gate, wire, sign, specification/identity,
  truncated trace and exhausted budget. Explicitly disclose any unproved
  encoding or implementation boundary.
- LEAN05 (FND08, W10): compare existing exact replay, proof production
  and checking separately on predeclared small and structured wide cases.
  Freeze inputs, outputs, budgets and versions. Report proof completion,
  unknowns, overhead, certificate sizes, trust assumptions and failures.

Gate: actual successful pinned build, named theorem/statement review,
axiom audit (no sorryAx or unjustified axioms), independent reproduction
where feasible, negative controls and actual Python-to-proof fixture.
No proof claim until checked. Strict kernel-only assurance must not
silently rely on native_decide or compiled bv_decide: these can extend
the trusted base to the Lean compiler. Audit dependencies and checker
configuration, reject sorry/admit and unauthorized axioms, review unsafe
escapes and statement changes. Source scanning alone is insufficient.
Consider lean4checker --fresh and comparator/external kernels when
compatible. Sandbox untrusted proof generation, pin lean-toolchain and
lake-manifest.json; never execute arbitrary generated proof scripts in
normal Python CI.

Stop after the five pilot items and review measured value. If Lean fails
to improve assurance for the scoped checker, retain the research artifact
and current exact replay. Full Lean integration is not a V0 release
blocker; changing this requires explicit owner decision. If successful,
promote only the proved profile with measured overhead and evidence.
Broader Hoare logic, multiword refinement, arbitrary angles, QEC and
proof-driven agent synthesis remain post-V0 candidates.

## Primary sources

- https://lean-lang.org/doc/reference/latest/Introduction/
- https://lean-lang.org/doc/reference/latest/ValidatingProofs/
- https://lean-lang.org/faq/
- https://lean-lang.org/doc/reference/latest/Build-Tools-and-Distribution/Lake/
- https://github.com/leanprover-community/mathlib4
- https://github.com/leanprover-community/physlib
- https://github.com/inQWIRE/LeanQuantum
- https://arxiv.org/abs/2610.17708 (QEDIA)
- https://github.com/google-deepmind/formal-quantum-computation
- https://arxiv.org/abs/2611.09822 (DeepMind)
- https://arxiv.org/abs/2605.16523 (Lean-QEC)
- https://arxiv.org/abs/2611.05047 (QECert)
- https://arxiv.org/abs/2607.05492 (Lean-Quantum)
- https://arxiv.org/abs/2602.16554 (MerLean)

Reading boundary: official documentation, project descriptions and paper
abstracts reviewed. No Lean library built, theorem checked or dependency
added here. Full paper/theorem inventory and pinned reproduction are
LEAN01 acceptance work.

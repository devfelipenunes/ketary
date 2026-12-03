# QContract: post-Alpha architectural decision candidate

Status: proposed, not public API and not release approval.

## Scope
Keep Python as the developer interface; intent and immutable ProgramIR remain independent.
Keep exact verification, numerical execution, and approximate synthesis separate.
No automatic claim that a numerical simulation proves a contract.
No external developer adoption or commercial validation established.

## Candidate decisions
1. Retain bounded wide-Clifford route and existing native verifier. Keep explicit PASS, FAIL, INCONCLUSIVE, UNSUPPORTED and admission errors.
2. Portable Clifford evidence: prioritize a versioned envelope bound to program and contract identity; independent full replay as baseline, optional checkpoints for transport/diagnosis only. Checkpoints do not reduce asymptotic work. Reject partial reports when complete evidence required. Do not claim authenticity, succinctness or Lean certification.
3. T-block transition specialization: only contiguous diagonal T/TDG blocks with arbitrary admitted Clifford prefix/suffix; odd residues on transverse Paulis expand to distinct orthogonal Pauli terms, so no single Pauli equality. Even residues reduce to exact Clifford actions. No general interleaved Clifford+T claim. Gate: implement independent replay and strict typed admission before promoting.
4. Equivalence up to scalar phase: cancel identical prefixes and suffixes; diagonal residuals compare per-wire residue mod 8, Clifford residuals compare conjugation of all 2n Pauli generators. Strict phase is separate; no inference from conjugation. Mixed residuals require explicitly admitted native route or remain unresolved. Charge full input scans and conservative residual work; aggregate budgets and no hidden fallback required in production.
5. Keep dense-vector opt-in and sparse budgets, no universal simulation claim. Qiskit/Aer/Stim/QCEC are independent comparators, not required core dependencies.
6. External corpus exclusions are product scope, not successful cases. QFT/general controlled rotations, dynamic operations and hardware execution remain separate future capabilities; do not approximate silently.

## Promotion criteria
- New code in SDK, not only diagnostic scripts; independently implemented checker, canonical serialization, digest binding, malformed-input and resource controls.
- Preserve exact Alpha behavior by default; documented opt-in profiles until qualified.
- Re-run R01–R08 regression plus native/core, wheel and OS qualification on integrated head.
- External pilot with developers and realistic agent tasks, capture false decisions and unresolved cases; no commercial or productivity claims without data.

## Evidence
R07 head d23ec29f036362d91c077aabf62abebf15a0a706, run 46797921431, 19 jobs approved.
R03 compact checkpoints, R04 multi-claim full replay, R05 structured T-block/QEC/QCEC, R06 independent blocks and residual Clifford, R07 diagonal residual and external corpus.
R08 adds bounded combined-route controls and corrected CDKM sizes; results pending at authoring.

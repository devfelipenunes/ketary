# R05–R08: Contract quality and independent evaluation gates

## R05 / R06 — matched mathematical scope

Run `python -I docs/qcontract/applications/evaluate_contract_quality.py`
in the qualified installed-wheel environment. Ten frozen authored cases
cover an ideal two-wire CX, two valid rewrites and seven genuine defects.
Compare all-input Z-only requirements (equivalent to exhaustive basis
population checking for this target) with all four conjugated Pauli
generators and a dense numeric full-operator reference. The generator
contract is complete up to global phase for this target because the four
generators generate the full two-wire matrix algebra and the commutant
consists of scalar matrices.

Expected: weak 4/7 defects detected; full 7/7; both accept three valid
variants. Verify each named obligation against an independent matrix
calculation and retain refuted property names. This is not a comparison
against all conventional testing, nor a unique QContract capability:
the matched full-operator baseline should also detect all seven.
A refuted property is not a root-cause explanation. Zero quota must
remain unresolved. Exact-head CI is required before reporting outcomes.

## R07 — agent and developer protocol amendment (#165/#462)

Reuse the three conditions in [method evaluation](../method-evaluation.md):
A Qiskit tests, B QContract with neutral reference, C QContract with
contract-first canvas. Separate human and agent cohorts. For agents,
freeze model/version, system instructions, tools, dependencies, maximum
tokens, time and number of attempts; use a fresh isolated workspace for
every trial. The independent reviewer creates unseen Clifford+T tasks
and freezes the oracle and rubrics before any run. Do not use the public
CX controls as held-out tasks. Keep the evaluator hidden from candidates.
For each matched task, randomize treatment and task variant, and record
source, status, independently assessed requirement correctness, real
defect rejection, allowed rewrite acceptance, unsupported/unresolved
handling, repair attempts, wall time and token use. Keep failed and
timed-out trials in denominators; distinguish model and tool failures.
A and B may use equally strong mathematical oracles where available.
No requirement may be weakened to make a candidate pass. Use a neutral
independent judge and report disagreement; predefine scoring and
exclusions. No participants or agents have been evaluated in this PR.

## R08 — integration and exit gates (#258)

- R01 #552 merged at 089149c; fresh integrated main qualification
  still requires evidence, distinct from its exact-head nine checks.
- R02/R03 #553 phase-GHZ work-budget experiment: exact-head CI and raw
  JSON review, including non-decisions.
- R04 #554 recovers legacy execution comparisons; all six research
  seed jobs plus regression jobs and artifact review. These are not
  direct contract-verification benchmarks; dedicated host #100 pending.
- R05/R06 this candidate: exact-head and integrated qualification of
  the new CX experiment and independent oracle; no new API.
- R07 reviewer approval and actual external experiments in #165/#462.
- R08 consolidate source SHAs, raw artifacts, decisions, limitations
  and open gates. No SDK publication, novelty claim, hardware guarantee,
  user productivity or controlled speedup claim.

Do not inflate the 25-application portfolio with these controlled
experiments. The roadmap ends with this evidence decision, not an
unbounded feature expansion.

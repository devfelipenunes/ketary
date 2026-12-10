# QContract — Verification-first product positioning

Status: owner-directed positioning update, 2026-12-10. Documentation only; no new API, runtime change, public release or expansion of guarantees.

## Product identity

- Category: quantum software verification infrastructure.
- One-line description: Contract-first verification infrastructure for quantum software, with a Python SDK for mathematical intent, bounded verification and replayable evidence.
- Tagline: Specify. Build. Verify. Trust.
- Initial audience: quantum software developers, researchers and teams building automated verification workflows. AI agents are a candidate audience, not a validated market.

## Product architecture and boundaries

| Layer | Role | Current scope |
| --- | --- | --- |
| Mathematical contracts | Specify independent, named properties and assumptions | Typed obligations in admitted domains |
| Python SDK and immutable IR | Author programs and contracts; preserve program identity | Independent core; optional adapters with limited admission |
| Verification engine | Establish or refute stated properties under explicit ideal semantics | Static Clifford Transition and StateEigen up to 1024 wires under quotas; optional native profile admits ten typed families with narrower domain limits |
| Evidence and replay | Retain and check portable reports and certificate identities | Bounded profiles; hashes are not signatures |
| Independent Lean verifier | Research on separate executable checking and mathematical soundness | Delimited formal model and replay hypotheses; no end-to-end proof of the Python SDK |
| Integration | Consume or export supported representations and support verification in development workflows | Existing optional Qiskit adapter; broader CI and SDK adoption are objectives, not established capabilities |

Only PASS for every required admitted obligation authorizes acceptance under the stated scope. FAIL is a refutation in scope; UNSUPPORTED and INCONCLUSIVE are non-acceptance, not counterexamples. No guarantee of complete specification, arbitrary non-Clifford verification, physical QPU correctness or quantum advantage.

## Competitive positioning

QContract complements general-purpose SDKs rather than aiming to replace them. Compare against property-based testing and formal/equivalence verification tools on matched tasks; do not claim unique novelty or superiority before independent comparison. Keep authoring ergonomics, native execution and integrations subordinate to verification utility. Preserve one canonical Python entry point.

## Priorities and acceptance evidence

1. Preserve the qualified local Alpha and exact rollback. Keep existing release, licensing and distribution gates.
2. Make verifier boundaries and a reproducible phase-defect example easy to understand. Demonstrate portable evidence and tamper rejection with the existing admitted profile.
3. Qualify the independent Lean verifier on exact scope and trusted computing base; document parser/identity assumptions, non-acceptance behavior and gaps. Obtain independent mathematical/security review (#788).
4. Compare actual defect detection and effort against existing approaches using identical obligations, positive/negative controls, unsupported cases, latency and memory (#507, #844). Do not conflate state simulation, property checking and equivalence.
5. Conduct real first-use developer trials and separate agent evaluation (#462, #165). Measure correct task completion, false acceptance/rejection, inconclusive rate and time; no adoption or productivity claim without evidence.
6. Prepare a scoped release and scientific manuscript once the existing gates are satisfied. No new issue or feature is required merely because of this positioning change.

See [current qualified local profile](current-profile.md), [methodology](method-v1.md), [product consolidation](product-consolidation.md), and [limits](v0-preview.md).

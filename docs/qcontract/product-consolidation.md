# Product consolidation — frozen functionality

Owner direction: prioritize one coherent QContract experience, external
evaluation and scientific communication, not new features.

Product category: quantum software verification infrastructure. The verifier and
replayable evidence are central; the independent Python SDK is the authoring
interface and optional adapters support bounded interoperability. See the
[verification-first strategy](verification-first-positioning.md). This changes
positioning and priority, not the frozen functional scope or release gates.

## Candidate integration

The three-way tree reconciliation combines the frozen architecture and
performance head `0a96cb80594a7f334b7a93fccb692911a90b5de4` with maintenance head `36e2ea3dd474167267a9f32f9e6ab990be13df89`.
No conflicting file edits were found against `8f5aa1c13e407be60a0b9a721a815034e1c5c877`. The research
branch #653 is not merged into the runtime. Preserve the original PRs and
their immutable artifacts. New exact-head native/core and differential
qualification is required; earlier independent results do not qualify this tree.

## Gates

| Gate | Deliverable | Status |
|---|---|---|
| P01 | Integrated candidate and exact-head CI | Candidate created; CI pending |
| P02 | One recommended installation and entry API | Core-first local guide; final public namespace pending |
| P03 | Reproducible first exercise with mutant and unresolved control | Automated check pending; human timing unmeasured |
| P04 | Native and core internal profile integration | Same-head Alpha checks pending |
| P05 | Review the existing 60 acceptance criteria, retired coverage and required checks | Pending |
| P06 | Independent review, controlled performance and five developer / 30 agent trials | External, no results yet |
| P07 | Scientific manuscript with reproducibility and limitations | Outline only |
| P08 | Reviewed release identity, wheel metadata and rollback | Pending; no registry authorization |

No alias that conflates incompatible types, no historical SDK, no new engine.
The final public import and distribution names require a separately qualified
migration. The current core is the recommended local starting point.

## External evaluation

Use [pilot gates](v0-pilot-and-rc-gates.md) and
[pilot handoff](v0-pilot-handoff.md). Freeze the exact integrated wheels,
tasks, held-out rubric and consent with a real independent reviewer before
collection. First-use target 4/5, median <=10 minutes; design target of five
minutes after installation is distinct. No participants recruited or trials run.

## Scientific manuscript plan

Working title: *Quantum Contract-First: Bounded Verification and Replayable
Evidence for Quantum Programs*. Outline: problem and prior art (quantum
Hoare logic, contract-based development and verification tools); typed
programs and mathematical intent; admitted semantics and resource limits;
independent Clifford replay and optional native verification; experimental
protocols and reproducible comparisons; threats to validity; discussion.
Use the existing research artifacts, report exact versions, denominators and
uncertainty; do not claim first-ever methodology, universal performance
superiority, Python formal proof, hardware validation or adoption.
An independent literature and scientific review is still required.

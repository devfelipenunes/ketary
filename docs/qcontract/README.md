# QContract — contract-first quantum software

## Proposed V0 release roadmap

See [V0 product, architecture and adoption roadmap](v0-roadmap.md) for the proposed independent SDK direction, 60 scoped deliverables, evidence gates and release boundary. Current Alpha remains Qiskit-authoritative until the architectural migration is qualified. All user-facing programming remains ordinary Python; no new language or DSL is planned.


Experimental local Alpha 0.1.0a3 candidate; not a public release.
QContract is a bounded contract and evidence layer for Qiskit source
circuits, not a replacement for execution, compilation or hardware.

## Start here

1. [Quickstart](quickstart.md): install, design one property, verify and challenge it.
2. [Tutorial](tutorial.md) and [practice tasks](practice.md): learn scope and diagnosis.
3. [Method v1.0 candidate](method-v1.md): the complete contract-first workflow.

## Scientific foundations

[Scientific foundations and research-to-engineering roadmap](v0-scientific-foundations.md)
connects the mathematical semantics, historical SDK research, scalability,
verification, evaluation and community goals to the existing V0 deliveries.

## Find what you need

| Goal | Documentation |
|---|---|
| Design requirements and controls | [Canvas](contract-design.md), [patterns](pattern-review.md), [quality tests](testing.md) |
| Look up API, scope and limits | [Reference](reference.md), [mathematical explanation](explanation.md) |
| Integrate verification in CI | [CI guide](how-to.md) |
| Evaluate concrete application decisions | [Application portfolio](applications/README.md) |
| Build algorithms and projects | [Practical guide](practical-guide.md), [modular example](project_example/verify.py) |
| Investigate composition | [Composition lab](composition-lab.md), [scope lab](scope-review-lab.md) |
| Audit the method | [Final audit](final-audit.md), [consolidation register](consolidation.md) |
| Research independent evaluation | [Evaluation protocol](method-evaluation.md) |

## Engineering history

[Methodology foundation](methodology.md), [rounds 1–5](five-review-rounds.md),
[rounds 6–10](workflow-rounds.md), [ten-cycle roadmap](ten-cycle-roadmap.md),
[N-front roadmap](n-front-roadmap.md), [master roadmap](../qcontract-alpha-master-roadmap.md)
and [execution register](../qcontract-alpha-execution-register.md).
Documentation follows Diátaxis: tutorial, how-to, reference and explanation.

Guarantees are limited to admitted ideal mathematical properties. Neither
external productivity nor hardware correctness follows from a passing contract.

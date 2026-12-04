# QContract — contract-first quantum software

## Current independent local Alpha

QContract is an experimental Python SDK for explicit mathematical intent and
bounded verification. The independent core owns immutable ProgramIR; Qiskit
is optional. The native verifier is a separate local profile with ten admitted
contract families and narrower domain caps. Neither profile is a general
hardware guarantee. The historical Qiskit-first method and examples below
remain useful research evidence, not the current core architecture.

## Start here

For the frozen performance candidate, use [clean core first use](alpha-performance-first-use.md).

1. [Local onboarding](v0-alpha-onboarding.md): install the reviewed core wheel, use the CLI and detect a phase defect.
2. [Capability and installation guide](v0-preview.md) and [developer reference](v0-developer-reference.md): select a profile, learn the API and its limitations.
3. [Method v1.0 candidate](method-v1.md): design the contract before the program.
4. [Local identity](v0-local-release-identity.md) and [RC stop gates](v0-pilot-and-rc-gates.md): experimental installation only, no public registry authorization.

The remaining guides refer to historical native or Qiskit-based workflows unless they
explicitly identify the independent preview profile. Do not mix imports or
assume identical semantics. See the [V0 roadmap](v0-roadmap.md) for the
unchanged 60 acceptance criteria.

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

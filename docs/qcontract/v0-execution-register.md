# V0 execution register

Baseline: main cd14de07f605af82ed36f61861792eea782b20d8 (roadmap #560).
Owner directive: ordinary Python SDK, no language or DSL. Independent
canonical program model is the proposed V0 architectural direction;
retain Qiskit optional interoperability and existing exact guarantees.

| Package | Status | Next gate |
|---|---|---|
| W01 | In progress | Consolidate #557–559, exact combined CI, old register crosswalk, ADR |
| W02 | Pending | Canonical runtime layout and wheel parity |
| W03 | In progress | Typed immutable circuit model, independent exact semantic fixtures |
| W04 | In progress | Width-safe observables, typed contract data and compatibility |
| W05 | In progress | #557 policy evidence and resource accounting |
| W06 | Pending | Portable evidence and independent replay |
| W07 | Pending | Sound composition and verified passes |
| W08 | Pending | Local execution and optional adapters |
| W09 | Pending | Public API onboarding and tooling |
| W10 | In progress | #558 profiling, frozen external benchmark corpus |
| W11 | In progress | #559 record audit; independent reviewer and real pilot outstanding |
| W12 | Pending | Qualification and owner-approved release |

This integration restores four source/documentation files from exact heads
#557 4db23d2, #558 b628a35, #559 80f9fe9 and all three workflow steps.
Each candidate's two workflows previously reported success; the integrated
tree is a new candidate and must be qualified. No new verdict or release
claim. Maintain the 60-delivery scope in v0-roadmap.md; only mark delivery
complete after explicit acceptance and evidence. External reviewer,
developer recruitment and dedicated host are not replaceable with CI.

# V0 Alpha closure — twelve-round execution register

Baseline main: `173a1d9b469bf27753a3e154b0e8bb4e6727c4ff` (#603 merged). Freeze functionality; no change to the 60 existing acceptance criteria. This register groups execution, does not promote partial acceptance to complete or authorize public publication.

| Round | Acceptance mapping | Current evidence | Remaining gate |
|---|---|---|---|
| R01 Integration | W01.01, W12.03 | #603 merged; #607 combines #605/#606 exact blobs | All checks on integrated head, supersession review |
| R02 Reconciliation | W01.01–02 | #604 crosswalk; 18 historical candidates closed after source/CI comparison | Semantic review #573/#566/#565/#511/#501 and mapping review |
| R03 Canonical source | W02.01–03 | #608 direct wheel candidate, 24 original modules | Final source ownership, remove duplicate staging only after parity |
| R04 Identity | W01.03–04, W02.04, W12.01 | #608 direct source package | Native Alpha already owns qcontract; separate internal bridge before renaming. Final name and release metadata |
| R05 Engines | W05.01–04 | #609 structural preparation admission | Actual native process and memory protection, measured costs and policy qualification |
| R06 Evidence | W04, W06, W07 | #612 envelope candidate | Independent native recomputation where admitted, checked lifecycle, exact merged evidence |
| R07 Applications | W02.05, W09.04 | #610 CI gate 25 applications / 157 cases on three OS | Inspect raw reports; complete independent authoring and ten-family API migration |
| R08 Scientific comparison | W10 | [comparison evidence](v0-comparative-evidence.md) | Integrated #607, controlled host or explicit residual decision, raw artifact reproducibility |
| R09 Security | W06.05, W12.01–02 | #603 core OSV; #607 notices; #611 optional dependency audit | Windows/remaining CI, inspect notices, target-specific inventory and review |
| R10 Developer experience | W09.01–04 | [local onboarding](v0-alpha-onboarding.md), existing installed examples and pytest | Final public namespace, updated reference and installed RC examples |
| R11 External evaluation | W09.05, W11 | [pilot tasks and gate](v0-pilot-and-rc-gates.md) | Independent reviewer, five actual developers, 30 actual agent trials, consent |
| R12 Release candidate | W12.01–05 | [RC gate](v0-pilot-and-rc-gates.md) | Frozen exact merged head, full CI and artifacts, approval; no tag/upload |

## Supersession reconciliation

On baseline above, exact file identity established for #580, #568, #554, #509, #508. For #601, #602, #581, #579, #572, #571, #570, #564, #559, #558, #557, #555, #551, source and tests were identical; differing workflow/staging additions were preserved in the current core test list, Alpha steps/triggers, Lean workflow or staging allowlist. All 18 closed as superseded, not individually merged. Retain branches. Remaining #573 (external corpus), #566 (bridge), #565 (contracts), #511 (effect contracts), #501 (old application atlas) contain differences requiring semantic review. Do not mechanically overwrite newer sources.

## Candidate dependency order

#607 and #608 can be qualified independently. #609 is stacked on #608; #612 on #609. #610 is independent; #611 is stacked on #610 to preserve the Alpha workflow. Reconcile exact tree and retarget children when parents integrate, preserve every test and trigger. Do not consider separately green heads equivalent to final integrated RC. No package has been uploaded to a registry.

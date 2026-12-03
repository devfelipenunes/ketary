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

## Supersession reconciliation (historical baseline)

On baseline above, exact file identity established for #580, #568, #554, #509, #508. For #601, #602, #581, #579, #572, #571, #570, #564, #559, #558, #557, #555, #551, source and tests were identical; differing workflow/staging additions were preserved in the current core test list, Alpha steps/triggers, Lean workflow or staging allowlist. All 18 closed as superseded, not individually merged. Retain branches. Remaining #573 (external corpus), #566 (bridge), #565 (contracts), #511 (effect contracts), #501 (old application atlas) contain differences requiring semantic review. Do not mechanically overwrite newer sources.

## Candidate dependency order

#607 and #608 can be qualified independently. #609 is stacked on #608; #612 on #609. #610 is independent; #611 is stacked on #610 to preserve the Alpha workflow. Reconcile exact tree and retarget children when parents integrate, preserve every test and trigger. Do not consider separately green heads equivalent to final integrated RC. No package has been uploaded to a registry.

## Integrated qualification checkpoint — 2026-11-30

Main `ac6874868c916034f30251107ba647ac102eb972` passed Alpha workflow
46468054141 and general workflow 46468054021. The three actual platform
artifacts were downloaded and independently checked: nine wheels, 246 RECORD
entries, exact commit and hashes, 25/25 application preparation parity
(157 cases each OS), 16 core and 11 optional components per platform with
no known OSV advisories in scope. Both pure Python distributions are byte
identical across the three qualified OS. Native binary reproducibility is
not implied. #620 integrated the offline matrix auditor at
`a5c5256980c72cbba04fdd581f9d988ca7c4a4eb`; exact-head final RC remains
unqualified. #616, #618 and #619 have integrated; historical #573, #566,
#565, #501 were reconciled, #511 explicitly deferred. No public upload.

## Historical distribution ownership and compatibility boundaries

The following identities describe the earlier closure baseline, not the current installable distributions. For the current metadata and CLI, use [local Alpha release identity](v0-local-release-identity.md).

| Local distribution | Import | Source owner | Installation |
|---|---|---|---|
| qcontract-v0-preview-local 0.1.0a0 | qcontract_v0_preview | packages/qcontract-core | direct core wheel, no mandatory dependencies |
| qcontract-alpha-local 0.1.0a3 | qcontract | packages/qcontract-native-api facade and selected research modules | qualified local native bundle |
| qcontract-native-alpha-local 0.1.0 | qcontract_native_alpha | packages/qcontract-native-engine/pyo3 | native wheel, internal extension |

These are actual current identities, not a proposal to publish them.
Do not rename the independent core to qcontract until the existing native
facade namespace collision has a tested migration and compatibility policy.
Keep Qiskit optional for QContract. Install only from a qualified canonical package.
A final public identity, stable import surface and owner approval remain gates.
Native mathematical source extraction still uses an explicit allowlist; a
facade move alone is not full native source migration.

Remaining fronts: integrated cross-platform CI audit, response and resource
boundaries, source ownership, stable package identity, benchmark trigger
coverage, historical 121-item crosswalk, independent review and controlled
evaluation, dry-run/rollback and exact frozen release candidate. No promotion
of the 60 acceptance criteria is implied by this checkpoint.

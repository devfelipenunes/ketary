# Repository maintenance

## Active development

The preserved Alpha baseline is `8f5aa1c13e407be60a0b9a721a815034e1c5c877`. Do not promote a next-version candidate into Alpha by housekeeping.

| PR | Branch | Reviewed checkpoint | Role |
|---|---|---|---|
| [#652](https://github.com/devfelipenunes/ketary/pull/652) | next/verification-session | `74c20302eeffe50aafb1b7c08872507cca4fe4ad` | Next-version architecture |
| [#653](https://github.com/devfelipenunes/ketary/pull/653) | research/next-scientific-validation | `80901c67975c8191f5c88a6edb83ab29e122c0bd` | Separate scientific research |
| [#655](https://github.com/devfelipenunes/ketary/pull/655) | next/evidence-performance-candidate | `0a96cb80594a7f334b7a93fccb692911a90b5de4` | Optimization, based on #652 |

The listed commits are checkpoint identifiers, not a promise that branch heads never move. #655 passed 13/13 internal workflows; [canonical integrated benchmark](https://github.com/devfelipenunes/ketary/actions/runs/46552201771) passed 6/6 configurations in shared CI. Dedicated-host benchmark and independent human review remain pending. No promotion or publication is authorized.

## Archived pull requests

Closed without merge. Branches and exact heads remain available; reopen only for a specific outstanding decision or experiment.

| PR | Branch | Commit | Reason |
|---|---|---|---|
| [#648](https://github.com/devfelipenunes/ketary/pull/648) | v0/public-core-identity-rehearsal | [c61a284](https://github.com/devfelipenunes/ketary/commit/c61a284de7a2dc3cfc8535f80ef448febcc330bf) | Deferred public distribution naming decision. |
| [#649](https://github.com/devfelipenunes/ketary/pull/649) | research/matched-workflow-pilot | [e76b2bc](https://github.com/devfelipenunes/ketary/commit/e76b2bce403755bb0998acc4e3772a1040652913) | Research-only cross-SDK comparison; preserved. |
| [#650](https://github.com/devfelipenunes/ketary/pull/650) | research/prepared-clifford-profile | [6294cb8](https://github.com/devfelipenunes/ketary/commit/6294cb870586d91daecdaa506f038deeec76baef) | Historical prototype; successor #652. |
| [#651](https://github.com/devfelipenunes/ketary/pull/651) | research/linear-composition | [e309db5](https://github.com/devfelipenunes/ketary/commit/e309db50a95b73855c96ecb1cb646b9c0c81137d) | Historical prototype; successor #652. |
| [#654](https://github.com/devfelipenunes/ketary/pull/654) | qualification/next-session-independent-oracle | [3c5af04](https://github.com/devfelipenunes/ketary/commit/3c5af04c91f787cb26baa1e71e230305a2627d1a) | Evidence-only satellite; author-run oracle, not independent audit. |

## Branch and CI hygiene

A point-in-time audit identified 423 remote branches and 110 workflow files on the Alpha baseline. Do not equate a closed PR with an ancestor of main: squash merges, research-only branches, and release rehearsals can contain unique evidence.

- Keep the default branch, protected branches, every open PR head/base, and the named scientific/release archive branches.
- Delete only branches whose exact tip is proven reachable from the current default branch, after refreshing refs and verifying the remote tip. Keep unmerged/squashed branches until separately reviewed.
- Do not delete or disable qualification workflows merely because they are old. Inventory triggers, required checks and artifact dependencies first. Preserve historical experiment provenance and avoid broad reruns from documentation changes where existing policy permits.
- Keep the canonical core and native package sources, research, docs and tests separate. Retired source and evidence remain recoverable from Git.

Run `python scripts/plan_branch_cleanup.py` from a Git checkout with authenticated GitHub CLI. It is read-only except for refreshing local remote-tracking refs; it prints eligible branch names and exact SHAs. Review the plan before deleting any branch; it never pushes or deletes.

## Release boundaries

See [Alpha closure](qcontract/v0-alpha-closure.md), [release validation](release-validation.md), and [security policy](../SECURITY.md). Existing review and exact-head CI requirements remain mandatory.

## Project identity

QContract is the only current product name. Use neutral historical terminology for archived material. Immutable evidence identifiers and the current repository URL are not a second product brand. Do not rewrite historical evidence or published commit identities.

### Retirement decision

Owner decision: do not maintain a second SDK or a historical Python namespace.
The former root installable package, its dedicated test/example tree and
obsolete experimental CI entrypoints are removed in this maintenance
candidate. The original code, tests, fixtures and evidence remain recoverable
at commit `8f5aa1c13e407be60a0b9a721a815034e1c5c877` and the previous
maintenance checkpoint `fc763c4dea556659b84f2c15b8df91aafb3bdf9c`. No history rewriting.

The current QContract core, optional native package sources, current
qualification scripts and QContract workflows are preserved, including the
native dependency audit. The retirement manifest lists every removed file.
Some retained research files still refer to earlier formats or adapters;
audit them before deletion. Historical wire/digest identifiers are not
rebranded. Required-check configuration was inaccessible to the connection;
this is a draft candidate, not permission to bypass protection or merge.
Do not count the retired test suite as current QContract test coverage.

The release and third-party entry documents now describe only current QContract profiles. The earlier namespace migration experiment is cancelled, not an outstanding deliverable. The 93 retired workflow files include historical experiments; review any unique acceptance coverage and protected-check requirements before merging this candidate.
### Remove private frontend dependencies

The optional native runtime no longer imports or accepts the retired frontend. Private preparation helpers now use the already-existing exact Qiskit adapter; the Pauli helper delegates to the existing strict specification admission. Public APIs and mathematical kernels are unchanged; original snapshot hash bytes are retained. Staging and installed-wheel AST audits reject retired imports even when deferred. Installed qualification additionally checks strict Pauli rejection and the exact packed snapshot identity. This changes native source and wheel hashes, so exact-head native qualification is mandatory. The earlier source checkpoint and next-version branches remain intact.
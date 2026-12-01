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
- Keep the canonical core and native package sources, legacy source, research, docs and tests separate. Do not erase tests or evidence for appearance.

Run `python scripts/plan_branch_cleanup.py` from a Git checkout with authenticated GitHub CLI. It is read-only except for refreshing local remote-tracking refs; it prints eligible branch names and exact SHAs. Review the plan before deleting any branch; it never pushes or deletes.

## Release boundaries

See [Alpha closure](qcontract/v0-alpha-closure.md), [release validation](release-validation.md), and [security policy](../SECURITY.md). Existing review and exact-head CI requirements remain mandatory.

## Project identity

QContract is the only current product name. Use neutral historical terminology for archived material. Existing compatibility identifiers, archived hashes and repository URLs are not a second product brand. A complete technical namespace and repository URL migration requires a separate compatibility-qualified change; do not rewrite historical evidence or published commit identities.

### Technical namespace rehearsal

A detached-worktree rehearsal inventories all tracked text, proposes an isolated historical import `qcontract_legacy` (not the current native `qcontract` or independent `qcontract_v0_preview`), and produces a patch and hashes. It preserves the actual repository slug and legal notices. Machine-readable and schema/identity-related changes are explicitly flagged; the patch is not authorized for integration until backward compatibility is reviewed. Core, dynamic and packaging CI exercise the transformed worktree; no remote writes or publication. The frozen candidate branches are not changed.
### Wire compatibility gate

Mechanical rename passed core, dynamic and packaging in run 46556221126, but changed the v1 producer field and native digest domains. A separate experiment compares old and proposed local installations with 64 generated circuits and failing witnesses, first proving mechanical incompatibility, then preserving the original protocol keys with the new distribution lookup. Native/core package source trees and original fixture are restored in the temporary worktree. Keep historical protocol fields and hash domains as immutable format identifiers; do not rewrite prior artifacts. The experiment does not establish compatibility of every research format or authorization to integrate.
### Scoped migration qualification

Run 46556845965 confirmed exact v1 circuit and evidence bytes in both directions (64 circuits, 64 witnesses, 512 negative checks), while the mechanical rename rejected all 128 original artifacts. The namespace rehearsal now applies the compatibility correction before full core/dynamic/packaging tests and emits a separately hashed scoped patch. It retains the canonical core/native trees and original fixtures/selected historical data byte-for-byte. No direct application or publication is authorized; check the actual patch and qualify any committed migration separately.
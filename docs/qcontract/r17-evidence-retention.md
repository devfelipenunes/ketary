# R17 — evidence retention and release risk controls

No public release is authorized. The runtime and API remain frozen.

## Superseded evaluation candidates

#680 integrated the experimental sources from #677, #679 and #681.
On main 2277eed47570190a8836c52403f3459d0d1d7c41, non-workflow
files from #677 (2/2) and #681 (4/4) match exact blobs. For #679,
3/4 match; the remaining validator uses equivalent SpecifierSet comparison
rather than raw Requires-Python string equality. The workflow is superseded,
not identical, and now contains R15/R16 controls.

Retain original PRs, run links, branches and evidence digests. Close redundant
PRs without merging once the consolidated rehearsal is accepted. Do not delete
the branches or count repetitions as independent scientific samples.
A hash verifies byte integrity, not signed provenance.

## Independent work packages

| ID | Scope | Gate and evidence |
| --- | --- | --- |
| I | Artifact longevity | Archive exact wheel bundles, manifests and evidence with immutable retention; detect expired artifacts and fail closed |
| J | Dependency provenance | Stage exact third-party wheels; retain hashes and index origin; build hash-locked offline inputs after review |
| K | Installed-file integrity | Verify wheel RECORD and installed module paths; inject one corrupted wheel and require pre-install rejection |
| L | Build reproducibility | Repeat build at same source/toolchain; compare pure-wheel bytes and document native differences, never imply unsigned builds are attestations |
| M | Compatibility | Run actual local wheel profiles on macOS and Windows after Linux, compare normalized inventories while allowing platform-specific packages |
| N | Release security | Separate protected release environment and OIDC review, least privilege, no publish step before explicit authorization |
| O | Operational diagnostics | Separate dependency resolution, install, import, verification and recovery errors; retain reports even on CI failure |
| P | Adoption evidence | Reproducible quickstart in clean environments; real independent pilots remain separate and unfilled |

The existing alpha component inventory includes Cargo resolution, notices and
scoped OSV snapshots; reconcile it with per-profile installed Python inventory
rather than inventing a new dependency count. A complete SBOM must additionally
cover build and target-linked native components, provenance, platform and hashes.
License declarations and discovered files are evidence for review, not permission
to redistribute. New vulnerability scans require a fresh timestamped source.

## Remaining release gates

Public package names, rights and version approval (D0), full real installation
matrix, independently reviewed license/provenance inventory, current advisory
snapshot, post-merge qualification, external pilot and dedicated-host benchmark
remain open. Do not reserve names, publish, tag or alter public metadata.

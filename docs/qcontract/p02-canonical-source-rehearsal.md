# Canonical source migration — review gate

The approved #661 checkpoint is fb9afe6a46cf01b5db857a036166ad4ba44ea5f1,
with all four Alpha jobs successful. Preserve its exact evidence.

## R29–R31

The rehearsal creates a detached temporary Git worktree at the exact
candidate commit. It moves the 28 core modules, entrypoint and package
marker into the proposed public qcontract path; updates core metadata,
CLI, bridge imports and native availability detection; and changes the
native metadata/extraction recipe to emit the private backend directly.
The proposed core wheel is built directly from that source checkout.
No namespace compatibility alias is installed.

Compare both normalized pure wheels byte-for-byte against the same-head
already tested relocated candidate bundle, audit RECORD, install the
direct core wheel into an isolated environment and check its three
verdicts and absent-native behavior. Retain the patch, its SHA-256,
source identity and reference inventory as separate qualification artifacts.
The matrix checks those identities on Linux, macOS and Windows.

## R32–R34

The patch only changes ownership/metadata and source paths. It is not
a complete integrated rename: existing consumer scripts, CI, tests and
versioned docs still require migration. Inventory old names and ambiguous
native imports instead of mechanically replacing them across historical
evidence. Existing reference fixtures, mathematical bodies, wire schemas
and digests must not change. The private native extraction of 32 selected
modules remains necessary; changing its target does not remove extraction.
No final package name reservation, canonical source commit, main merge,
tag, upload, or new functionality is authorized by this rehearsal.

Acceptance W01.04, W02.01–05, W04.05, W09.03 and W12.02–03: evidence
narrowing only, not new criterion sign-off. The original 60 dispositions
remain 14 verified, 39 partial, 2 pending, 5 external. Protection settings,
semantic retirement review, human pilot and dedicated host remain gates.

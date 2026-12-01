# Native source closure — draft

Checkpoint #664 at a29a23f81870252d30700afe9320ca7280252b04 passed all
nine triggered workflows, including Alpha and comparative B1–B5.
The approved tracked private runtime had already matched its old
extractor byte-for-byte on all three operating systems.

This draft removes 141 files: duplicate source and facade files and the
obsolete native research lab entrypoints and scripts. They are not
deleted from Git history. The exact reference commit and each original
Git blob identity are recorded in native-source-closure.json. To inspect
or reproduce those research sources, use an isolated checkout of the
reference commit, not a compatibility namespace in the current SDK.

The 36 retained private package files (32 runtime modules, the facade,
stub, package marker and private initializer) must match the frozen
qualified blob identities. Build-time metadata hashes the current
canonical bytes; the source and runtime hashes now coincide. No
extractor or second live Python implementation is needed to build.
The repository-surface workflow independently checks all 177 recorded
blob identities against the pinned reference checkout, verifies absent
retired paths and inventories direct executable references, ambiguous
bare imports and historical documentation mentions. Literal-path/AST
analysis is not proof of dynamic dependency closure.

The retirement is intentionally broad within the obsolete research lab.
Do not merge until the full affected workflow matrix is approved and
reference findings are reviewed. The old research scripts are no longer
supported as current checkout entrypoints. No change to mathematical
bodies, wire identities or public functionality; no public release.
The acceptance ledger remains 14 verified, 39 partial, 2 pending,
5 external. External pilots and controlled-host evidence remain open.

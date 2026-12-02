# QContract — candidate interface freeze (R05)

Status: local candidate, not a stable public release. Baseline is qualified
R03 commit 5ce2a3650e9e91ba676dfb85916167e861b3ada1, Alpha run 46805325598,
Linux artifact 15567444047, core SHA-256
71dda4cfddc6fe9938b23bf3bb718a91620b4379ec383fa4b7c707c2f0637aa0.
Reference bytes and signatures were captured from that core wheel. Official
compatibility gates run with the supported Python 3.12 installed package.

Frozen candidate surface: bind, SDKPolicy, BoundContract.verify/explain/replay/run,
replay_evidence, SDKSession.verify/execute_verified, SDKReport.require.
No change to legacy root API. Preserve defaults, keyword-only policies,
explicit references and fail-closed execution. Preserve canonical v1 evidence
bytes for representative Clifford, checkpointed Clifford and structured mixed
fixtures. Report bytes are not signatures and include no original program.

Any intentional future incompatible change needs a new schema/API version,
a compatibility decision and regression coverage. Internal modules, timing,
and unsupported profiles are not frozen. Logical work does not bound CPU/RSS.
No new mathematics, new package name, or public publication in this round.

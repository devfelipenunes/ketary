# Lean certificate research — L04/L05/L07/L08

Research branch only. Alpha remains frozen at 73b6d2f38a6e743619a7c79f41ef3c7d13b97988. No Python API or runtime changes. New Lean statements and CI must be checked before making any theorem-completion claim.

- L04: local two-wire exact Gaussian-integer matrix columns. H unnormalized; its nonzero scalar cancels from the intertwining relation. Six gates, fixed orientation, 32 signed Paulis, four basis vectors = 768 finite cases in a kernel-checked theorem. Complex embedding and general linearity/refinement remain open.
- L05: arbitrary finite lists over this fixed two-wire alphabet, walk append/composition. No arbitrary-width concrete matrix theorem.
- L07: typed trace checker soundness/completeness and structural binding of gate list, initial and final Pauli, and logical gate-visit budget. Certificate acceptance implies the model walk reaches the goal. This does not prove SHA-256, canonical JSON, Python replay, or general matrix semantics. Six kernel-decision examples include a valid certificate and five invalid controls.
- L08: export 384 fixtures (12 sequences x 32 Paulis) including intermediate states; compare against installed Python wheel, direct exact small-matrix oracle, sign mutants and insufficient-work controls. Finite differential, not refinement theorem. Lean is still not a Python runtime dependency.
- L06/L09/L10/L11/L12: structured T semantics, wide-mask refinement, overhead, parsing/security proof and independent review remain open.

Acceptance: successful pinned Lean CI; no sorryAx or unauthorized axioms in named theorems; raw proof output and differential report preserved; no unresolved mismatch. Do not merge into frozen Alpha or claim independent review. Next: derive exact Gaussian coordinate linearity and circuit-level matrix relation, then arbitrary-width embedding and actual typed/serialized certificate decoding.

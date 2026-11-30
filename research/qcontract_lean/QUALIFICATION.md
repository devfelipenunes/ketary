# Lean research qualification — bounded checkpoint
Evidence head: `ba174aa44ae22477d3479bc6b6a6540e2dca6ece`; frozen candidate: `74c20302eeffe50aafb1b7c08872507cca4fe4ad`. This is a research checkpoint, not a product release, independent review, or certification. Lean 4.32.2. [Run 46519373871](https://github.com/devfelipenunes/ketary/actions/runs/46519373871) completed successfully. The original ZIP (artifact 15425774957) was independently inspected within the author-controlled review; SHA-256 and CRC checked. The manifest records each of its 13 members. Hashes provide integrity relative to the recorded reference, not authenticity by themselves.

## Claims ledger
| Area | Established in Lean | Remaining gap |
|---|---|---|
| Local algebra | Six two-wire signed Clifford propagation rules, exact single-qubit matrices (H scaled by 2), exact local CX entries | General complex matrix/tensor representation and all-gate global conjugation |
| Masks | Fixed-length encoding injectivity, Nat bit read/toggle laws, pointwise agreement of mask and Boolean execution for six gates and arbitrary finite operation lists | Python integer semantics/refinement, explicit invariant that upper mask bits remain zero for admitted inputs |
| Tensor | CX context with factored spectator entries, distinct wires and explicit spectator assumptions | General tensor indexing and arbitrary operator semantics |
| Cache/composition | Abstract deterministic verification, exact trusted cache reuse, logical charge and budget bounds | Actual cache key serialization, trust/invalidation and native route implementation; charge_independent is reflexive, not a nontrivial cache theorem |
| Replay | Soundness/completeness of local decoded trace model; identity-bound decoded trace | Independent Python generator-multiplication replay at arbitrary width, byte grammar |
| Envelope | If typed envelope is accepted, identity, trace length, goal validity and abstract mask/Boolean result follow | JSON parser/canonicalization, SHA-256 semantics, raw byte cap, actual PASS/FAIL/report semantics, Python code refinement |
| End-to-end | Model-to-model run_refines and envelope_sound | Full implementation proof not established |

The envelope checker recomputes the mask trace; it is not the independent Python checker. The key is an abstract equality key, not a cryptographic authenticity assertion. The theorem covers the supplied replay-order list, not parsing arbitrary programs or execution on hardware. Finite conformance complements proofs but does not establish source-level equivalence. No claim about T/TDG, native, noisy hardware, or all ten contract domains follows.

## Evidence
60 audited named declarations across nine audit logs: 19 without axioms, 24 propext only, 16 propext/Quot.sound, 1 additionally Classical.choice. No sorryAx. This is a declaration count, not 60 independent guarantees; includes the reflexive charge_independent and directly specialized results. Four bridge JSON reports: 588 session fixtures (338 admitted/250 rejected); 1152 local traces with 2304 verdict and 2304 altered-trace controls; 384 numeric rows and 56 malformed-type controls; 2816 embedding scenarios. Do not sum overlapping test populations into unique coverage. No new Python experiments were run for this checkpoint. Lean warnings about unused simp arguments are nonblocking and retained verbatim in the artifact.

## Disposition
R01–R06: approved within the stated model boundaries. R07: typed schema only, raw serialization remains open. R08: model-to-model refinement approved, implementation refinement remains open. Preserve research head and evidence before further proof expansion. Prioritize admitted-mask bound preservation, arbitrary-width independent replay refinement, and a specified raw-byte grammar only if pursued as separate research. Product candidate remains unchanged. P0 dedicated benchmark and external adversarial review are unresolved; formal freeze not authorized. QBricks original replay failed (CVC4 1.7 missing; CVC3 timeout); source recovery failed (404/TLS); Silq smoke passed. IBM physical and independent LLM trials not executed. No merge or release.

To verify the archived evidence locally, download the original artifact ZIP and compare the ZIP hash and each member with qualification-manifest.json. The manifest applies only to that exact run, not a later re-run.
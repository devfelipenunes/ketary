# Review of V0 criteria without direct historical mappings

This is a semantic gap review of the 12 criteria reported by #628, not a
replacement of the 121-item crosswalk. Related historical tasks are not
automatically equivalent; original requirements and verdicts remain intact.

| V0 criterion | Related original tasks | Review disposition |
|---|---|---|
| W01.02 | A03, A04, C04 | Structural crosswalk verified separately; semantic reconciliation is its own V0 requirement; reviewer sign-off remains. |
| W01.05 | B601, B602, B604, T15 | Related reproducibility and onboarding baselines; not equivalent to a frozen integrated reference fixture set. |
| W03.03 | D16, M01 | Related composition and semantics; explicit typed parameters, wire mapping, bounded repetition and source provenance have distinct acceptance clauses. |
| W05.05 | B301, B304; audit:M03 | Finite exact angle binding has an explicit audit mapping, not a one-to-one historical delivery. Preserve finite-only scope. |
| W07.03 | B404, D16 | Pass trace, immutable identities and resource metrics require additional direct evidence. |
| W07.04 | B404 | Existing inverse cancellation evidence is scoped; do not equate it to arbitrary optimizer transformations. |
| W08.01 | D20, B302 | Checked execution and comparison are related, not identical to bounded local reference execution and seeded sampling. |
| W08.02 | D14, D20 | Shared execution protocol and explicit capability/error semantics are distinct. |
| W08.04 | B404 | Static OpenQASM subset roundtrip is a distinct V0 criterion; do not infer equivalence from transpilation. |
| W09.01 | T08, D18 | CI workflows are related, not proof of CLI commands, output schema or exit policy. |
| W11.01 | D14, D17, B701 | Read-only agent interface and frozen intent are explicit V0 acceptance requirements. |
| W11.04 | T12, T14, B704 | Documentation and recruitment relate to pilot onboarding; external onboarding is not established. |

All 12 remain in the original 60-item ledger and must be assessed independently.
No new functionality is authorized by this review. No status is promoted.
Do not fabricate direct mappings just to raise the 48/60 historical mapping
metric: V0 adds explicit acceptance detail and the audit namespace is separate.
The original crosswalk preserves every historical requirement; the independent
reviewer and owner must still resolve any incompatible or deferred requirement.

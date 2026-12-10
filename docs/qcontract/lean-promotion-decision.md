# Lean v1 promotion decision record

Status: PROPOSED; no independent approval, public binary distribution or stable designation.

## Decision scope

The first profile is an optional independent verifier of ideal signed-Pauli Clifford Transition certificates on Linux x86-64, 1–1024 wires, <=4096 gates, ASCII canonical bytes and documented limits. Interface qcontract-independent-verifier/v1. No StateEigen, generic non-Clifford, alternate transport, hardware, Windows/macOS or claim of full SDK proof. Maintain exact release identity, rollback and fail-closed behavior; QContract Python core has no mandatory Lean dependency.

## Evidence and clearance

| Gate | Disposition |
|---|---|
| Maintained source | #881 integrated; 27 exact origin blobs, 20 Lean modules |
| Interface and package | #881 8/8 workflows and both main checks passed; native digest preserved, deterministic same-input archive |
| Formal evidence | 23 named reports audited; exact statements available in qualification artifact; independent semantic and TCB review pending |
| Licensing | Exact upstream Lean commit f3b06c705e6c85f5314019d5d3baab0fec5b580c; LICENSE blob 813da297567374691eaae7a88739dbbefd2afdfd and LICENSES blob 37427171b06efa9b2d05065de853f2bf93d63df0 inspected. Lean Apache-2.0; bundled GNU MP LGPLv3 and other notices. Static linkage and redistribution obligations remain unresolved. |
| Independent review | #788; no reviewer assigned, no report received |
| Owner decision | Pending, after all applicable gates |

Sources: [Lean LICENSE](https://github.com/leanprover/lean4/blob/f3b06c705e6c85f5314019d5d3baab0fec5b580c/LICENSE), [LICENSES](https://github.com/leanprover/lean4/blob/f3b06c705e6c85f5314019d5d3baab0fec5b580c/LICENSES), [Linux toolchain packaging](https://github.com/leanprover/lean4/blob/f3b06c705e6c85f5314019d5d3baab0fec5b580c/script/prepare-llvm-linux.sh). Upstream bundles may include GMP, libuv, OpenSSL and C++ runtime archives; not all bundled archives necessarily enter this executable. Actual linked components must be established from linker map/flags and ELF information, not ldd alone. CI now retains exact upstream texts and installed notices, static archive hashes and link map; inspect successful candidate evidence before declaring the audit complete. Mere notices may not satisfy LGPL static-link obligations (e.g. corresponding source/relinking requirements where applicable). Do not redistribute the binary without determining applicable terms. Not legal advice.

## Release decision alternatives

A. Maintain internally qualified candidate while completing independent review and redistribution obligations (current).

B. Support a narrow source-build profile after independent review and explicit owner approval of support/compatibility and source-license obligations; users obtain the pinned upstream toolchain and build their own binary. No hosted compiled binary or package by implication. This reduces redistribution concerns but does not automatically clear them or remove the independent review requirement.

C. Publish a compiled binary only after documented exact linked-component license clearance, all required notices/source/relinking materials as applicable, independent review, immutable release identity and explicit owner publication authorization.

## Reviewer handoff

Possible relevant groups, not contacted and not endorsements: [Quantum Formal Initiative](https://qform.al/) (Lean 4 quantum information formalization), [inQWIRE LeanQuantum](https://github.com/inQWIRE/LeanQuantum) (Lean quantum library), [Verified Quantum Computing Lab](https://vqc.cs.umd.edu/) (quantum software verification). First approach QFormal for mathematical Lean scope and a separate systems/licensing review if needed. Verify independence, consent, availability and conflicts before sharing a private artifact. See [review packet](lean-review-packet.md).

Suggested invitation (draft, not sent):

> Subject: Independent review request — QContract Lean certificate verifier
>
> Hello, I am developing QContract, a Python-based quantum software verification project with a separate Lean 4 certificate checker for bounded signed-Pauli Clifford transitions. I would like to request an independent technical review of its precise theorem statements, assumptions, certificate checking, and limitations. The initial target is Linux x86-64, 1–1024 wires and at most 4096 gates. We have a pinned source and reproducible qualification packet, including negative controls and known trust assumptions. We are seeking criticism rather than endorsement; a narrower scope or rejection is an acceptable outcome. Would someone in your group be interested in reviewing the scope or recommending an appropriate reviewer? I can share the exact source and reproduction packet after confirming availability and access.
>
> Best regards, Felipe Nunes

## Final sign-off (unfilled)

Reviewer, conflict declaration, exact candidate SHA and artifact, independently reproduced results, findings and remediation: pending. License/distribution decision with obligations and evidence: pending. Owner approval of specific profile, version and distribution route: pending. No automatic publication.

## Source-build route preparation — 2026-12-10

#882 merged at e9a13dcd22e788a21c9f56f8f9c50d2de105daa0 after 3/3 workflows passed. Original artifact 16431392172 verified and link map inspected (see #788); GMP static archive member references confirmed. Route B is the recommended initial support decision, subject to independent review, source-license clearance and owner approval. [Local source-build procedure](lean-source-build.md) is submitted for CI; no public binary is authorized. The QFormal official [contact page](https://qform.al/contact.html) lists the Lean Zulip Quantum Information channel and @QFormalInit; its email field was blank when checked, so do not invent a recipient. The outreach draft above is prepared, not sent.

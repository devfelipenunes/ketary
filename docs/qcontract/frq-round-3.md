# FRQ R03 — release candidate evidence and independent review packet

Runtime baseline main 9f932f7678768d45d1a8ac40be6679a869955395. Qualified audit head 59c9bfa0ef7b5e5fcf66752a0831fbecfcaa09fb: 7/7 workflows, 30/30 jobs (canonical 3, FRQ 3, rehearsal 8, repository 1, identity 1, Alpha 4, applications 10). No production source changes. The later mutation harness head still requires qualification.

## Verified bytes and recalculated records

Downloaded 14 original ZIPs (3 FRQ, 10 application/DX, 1 matrix) and independently matched all API SHA-256 and CRC. All 13 embedded core wheels match the exact qualified main SHA-256 d1a439909285da53cc5906c558e45f711847b1eff04eba5b0cd548f5ab33c1ab. 572 RECORD rows independently checked; all ten application commit.txt files identify the qualified audit head. Matrix and release rehearsal reports now explicitly say repacked-directory; status passed. F01 and F05 closed for this scoped evidence (not a signature or legal clearance).

- FRQ run 47117586901: 300 identical seeded circuits repeated across three OS, 2700 execution comparisons; 3600 contract verdicts, 726 PASS, 1386 FAIL, 1488 UNSUPPORTED; no discrepancy among 2112 definitive verdicts. Raw contract rows identical. Maximum numerical discrepancy 1.1710090180710446e-15.
- 900 replays, 1800 execution gates, 333 changed-verdict controls, 2985 changed-byte controls. New structured controls: 220 per OS, 660 total (216 compact, 168 checkpointed, 276 specialized); all recorded invalid, none established. 36 additional identity/budget controls executed. These are repeated controlled tests, not a security certification.
- Application run 47117586338: 187 rows (177 applications + 10 DX). A01 1134 cases/252 restored/882 rejected; A02 96/96 equivalence agreement; A03 four no-improvement rows within numerical precision; A04 correct/global-phase accepted, dirty ancilla/phase rejected; A05 quantum .45, linear .48125, RBF .91875, polynomial .89375; A06 6/9 wins against each reference; A07 quantum 47/384 vs uniform feasible 227/384; A08 18 synthetic risk rows; A09 max absolute parity error 1.3073986337985843e-12; DX scripted only. No hardware or financial advantage claim.

## Source mutation testing

Ten deliberately altered source copies, each with a passing baseline and assertion-based targeted probe, executed locally on extracted verified core under Python 3.13.5 (unsupported diagnostic). 10/10 detected: all-required to any, omitted execution gate, partial PASS replay acceptance, removed program identity, removed replay budget, ignored evidence verdict, wrong reference identity, lost Pauli sign, strict-phase misadmission, non-Pauli structured transition. Zero survivors and zero crash-only detections. Not a global mutation score, not an independent test suite adequacy claim. New FRQ workflow repeats probes under Python 3.12 on all three OS, results pending.

## Review handoff — issue #788

Independent reviewer receives immutable source and core hash above, [FRQ evidence](https://github.com/devfelipenunes/ketary/actions/runs/47117586901), [scientific evidence](https://github.com/devfelipenunes/ketary/actions/runs/47117586338), [Alpha matrix](https://github.com/devfelipenunes/ketary/actions/runs/47117586238), and prior [main matrix](https://github.com/devfelipenunes/ketary/actions/runs/47109709145). Use existing sdk-independent-review-handoff.md.

Required review domains: signed conjugation and state/transition distinction; structured-T admission and residual global-phase semantics; independently recompute selected fixtures and adversarial identity/budget controls; assess fail-closed lifecycle and trust boundary; examine shared assumptions between producer and replay. Record actual reviewer, independence, exact wheel, method, expected/observed results, severity and disposition. Do not infer approval from automated CI. No reviewer has been engaged or approved in this round.

## Release disposition

F02 corrected docs and passed observed identity/core/rehearsal checks; full release wording and final head still need review. F07 Python 3.12 passed. F03 independent mathematical/security review still blocking; F04 actual distribution license/provenance clearance open; F06 14 verified/39 partial/2 pending/5 external historical criteria, no silent waivers. F08 dedicated host and human/agent studies not performed; only explicit eligible deferrals. Core-only GitHub prerelease is proposed, no native bundle, PyPI, tag or publication. Keep release blocked. No new issues duplicating existing #35/#258/#787/#788/#100/#165/#462/#507.

# Independent first-use handoff — local profiles only

Alpha is a reviewed local wheel, not a package on PyPI. Follow current-profile.md and independently verify the wheel hash. Beta.1 and Beta.2 are separate experimental staged wheels from #851; their hashes must come from the selected artifact, not the Alpha hash. Do not install them in the same environment.

## Protocol
Recruit consenting independent developers (target five), record prior quantum/Python familiarity, exact wheel and environment. No personal data in public artifacts. Give only the canonical start page and the following held-out tasks; evaluator keeps reference rubric private until completion.

1. Install Alpha offline, confirm distribution metadata, pip check and no mandatory Qiskit/NumPy.
2. Specify an ideal Bell property set before building the circuit; verify and independently replay.
3. Modify the circuit so Z-basis frequencies alone miss a phase defect; explain which contract rejects it.
4. Try a supported resource-limit failure and an unsupported gate/profile; explain why neither authorizes execution.
5. Recreate a fresh environment from the audited Alpha wheel after removing the trial environment. Optional separate Beta trial uses an explicitly staged variant.

Record installation success, time to first valid contract, errors, API discovery, correctness, repair attempts and feedback. Suggested target 4/5 complete and median <=10 minutes after installation; not yet measured. Automated smoke cannot substitute for human evaluation.

## Distribution controls
Use Python 3.12; unsupported Python should fail metadata admission. Check wheel RECORD and hash; no untrusted same-name index packages. Keep staged Beta and frozen Alpha isolated. For rollback, discard venv and recreate from exact retained wheel. Review R14 distribution gates before any registry action; separate owner authorization is required.

Automated profile rehearsal: see [local distribution and recovery](review-local-distribution-rehearsal.md). It is not a human participant result.

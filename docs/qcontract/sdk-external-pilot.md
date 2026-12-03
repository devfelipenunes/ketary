# QContract — external developer pilot protocol (candidate)

Status: prepared, no participant study conducted. Use only a qualified immutable
candidate and platform-specific wheels from the exact GitHub Actions run.
Do not treat self-tests or agent runs as independent developer feedback.

## Installation
Record OS, Python 3.12 patch version, commit SHA, artifact ID, and SHA-256 of
every wheel. Verify the manifest and hashes before installing into a clean
virtual environment. Install local wheels using pip with --no-index --no-deps,
then run pip check. No hardware or payment credentials required.

## Tasks (same fixed intent for both SDKs)
1. Bell-state contract: establish XX and ZZ; add a mutation and show rejection.
2. Structured T block: establish a commuting Z transition and refute X.
3. Equivalence: T squared versus S inside an otherwise identical program;
   change one operation and check that the verdict changes.
4. Independent replay: transfer the program, intent, references and evidence
   to a separate clean environment, replay, mutate one verdict, and reject.
5. Resource policy: lower the work limit; show that inconclusive and unsupported
   do not authorize numerical execution.

For a baseline use Qiskit/Stim/QCEC where semantics overlap, record differences
in assurance and dependencies; do not pretend that arbitrary matrix checks
are exact formal proof. Freeze tasks and scoring before participation.

## Record
For each participant and task: anonymized ID, experience band, SDK version,
completion, time, incorrect accepted result, unresolved case, help requests,
installation blockers, reproducible code and feedback. No invented scores.
Request consent before collecting code or identifiable information.
Target 3–5 independent developers as an exploratory pilot, not a statistically
powered productivity study. Keep unsuccessful and abandoned tasks.
No external invitations, release publication, or adoption claims yet.

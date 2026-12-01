# Pre-alpha developer pilot protocol

This is a proposed formative usability study, not a completed experiment.
Freeze the exact commit and use the same Python 3.12 environment and dependency
versions. Recruit five consenting developers with varying quantum experience.
Do not collect credentials, private projects, names or contact details in
public artifacts. Use participant codes and obtain permission for any logs.

## Tasks

Give the problem specification, not the reference implementation. Keep the
same mathematical problem and accuracy criteria for both approaches.
Provide equivalent documentation and record assistance.

| Task | Expected outcome |
|---|---|
| Install and Bell | Fresh environment, frozen XX/ZZ intent and correct verdicts |
| Signed phase defect | Reject the phase mutant despite unchanged measurement frequencies |
| Clean workspace | Explain the initialization assumption and verify the admitted property |
| Budget and scope | Distinguish PASS, FAIL, INCONCLUSIVE and UNSUPPORTED |
| CI evidence | Persist a report and reject unestablished required claims |

Use [the pilot handoff](qcontract/v0-pilot-handoff.md) and
[the RC gates](qcontract/v0-pilot-and-rc-gates.md). The authored examples
are calibration only, not independent participant results. Do not require
the Qiskit participant to use QContract-specific artifact schemas.
Counterbalance order between Qiskit and QContract, with independently
reviewed matched variants. Record prior experience and order.

## Measurement

For each task record completion status (correct, incorrect, incomplete),
elapsed active time, attempts, documentation lookups, assistance, observed
mistakes (wire order, mutation, phase, decoding, guarantee scope), source
token count and self-rated clarity (1–5). Set a common 20-minute task cap;
report incomplete/censored tasks separately, not as successful timings.
Record environment, task variant and SDK version. Ask what concepts were
hard to discover and which abstractions helped or obscured understanding.

Report paired task-level results, medians with individual anonymous
observations, and qualitative issues. With five participants this is formative;
no statistical superiority or population-level conclusion is justified.
Prioritize correctness and clarity over fewer tokens. Do not publish private
participant data. No participant recruitment or data collection is implied
by this document.

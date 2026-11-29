# Agent trial audit — candidate supplement to #165/#462

Use `python -I docs/qcontract/applications/audit_agent_trials.py --self-test`
to test only the counting logic. For real data use `--plan plan.json
--results results.json`. The plan is a reviewer-approved immutable JSON
object with review_status, review_record, model_id, configuration_sha256
and slots (id, block, arm). Each matched block contains one A, B and C
trial. Freeze the complete plan including task/version hashes, random
assignment, assistance, budget and evaluation rubric before collecting
outputs. Each result has id, plan_sha256 (canonical JSON digest),
outcome (completed, timeout, tool_error, model_error), evidence_sha256,
tokens, elapsed_ms and boolean scores for scope, correctness,
defect_rejection, allowed_variation, unresolved_handling.
The independent reviewer supplies scores and evidence; never use
participant-provided success flags. The audit catches duplicate records,
unbalanced blocks, missing slots and scores on failed executions.
It reports raw counts with all planned slots in the denominator.
Review and hashes are declarations, not authenticated signatures.
Do not infer statistical significance or invent independent approval.
No actual agents or participants have run in this candidate.

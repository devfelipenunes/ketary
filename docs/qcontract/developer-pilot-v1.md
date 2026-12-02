# Developer pilot v1 — proposed human evaluation, not recruited

Objective: assess whether Contract-First authoring reduces effort and errors for developers using installed QContract versus an equivalent Qiskit workflow. This packet is ready for review; no participant has consented, no study has been performed, no invitation sent.

## Recruitment and consent

Target five volunteer developers with documented Python and quantum experience; participation voluntary, no real project secrets, no employer data, optional anonymous IDs. Explain purpose, time budget, data recorded, ability to withdraw, and who can see results before requesting consent. Do not include identifiable raw data in repository artifacts. Do not present performance as an employment assessment.

## Evaluation design

An independent reviewer selects matched unseen tasks and freezes intent and reference grader before enrollment. Each participant receives both SDKs with equivalent install-ready environments, documentation, equal time limits (proposed 20 minutes per task), same allowed assistance and no cross-arm reuse of solutions. Counterbalance order (three QContract-first, two Qiskit-first, randomized assignment); use distinct matched task variants to reduce learning carryover. Record background and prior SDK familiarity separately, not as exclusion after results. Use the independent signed-property grader from agent-study-protocol-v1 for the admitted Clifford subset. One task per arm must include a defect that a computational-basis histogram cannot detect. Keep contract/specification immutable in each arm; actual work must be done by the participant.

## Metrics and acceptance draft

Record anonymized participant ID, arm, task variant, installed wheel hash, time to first correct result, final correctness, failed attempts, repair count, error taxonomy (environment/API/format/mathematical/budget), subjective clarity on 1–5 scale and free-text comments. Separate installation time from active coding. Record timeouts and failures, never omit them. Report individual paired differences and denominators; sample of five is exploratory, no general productivity claim. Proposed gate: at least 4/5 complete the core lifecycle with QContract, no incorrect acceptance of a refuted intent, compare median paired time rather than only success. Independent reviewer must approve tasks and rubric before enrollment.

## Model pilot

Use actual pinned Qwen2.5-Coder 1.5B and 0.5B models on the same public tasks, same prompts, bfloat16, 512 token generation cap, one repair attempt and the same bounded AST interpreter. Record actual completions and all failed attempts; never execute arbitrary generated Python. This is an exploratory size comparison, not the held-out 30-trial autonomous-agent study. Historical results used float32 and an older wheel, so compare the two new arms directly, not as an isolated causal comparison to history.


## Installed developer smoke test (R06)

The automated lifecycle control is not a substitute for a participant study. It starts from a fixed contract, binds a numerical variational template, selects the actual circuit, independently verifies the intent, compiles and runs it, and checks rejection of a mismatched circuit. Numerical search alone is not proof. The additional controls check explicit tolerance failure, budget rejection, incomplete search and optional vector execution.

For numerical work, the existing default remains unchanged. Select `synthesis="bounded_shortest"` explicitly when a larger bounded search is desirable. The estimate is phase-insensitive and not an exact certificate; a miss does not prove impossibility. The separate `dense-vector` execution policy requires NumPy installed explicitly; use it only for supported dense workloads. The aggregate optimizer currently requires the original `dense` policy. Its budget counts logical amplitude visits, not time, memory, synthesis or scoring. Inspect `stop_reason` and `result.search.complete` before interpreting an incumbent as complete.

Acceptance of this automated smoke test establishes reproducible behavior for these examples only. Human participant and held-out agent studies remain unperformed.

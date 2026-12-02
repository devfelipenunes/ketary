# R06 model pilot diagnosis and design

R04 artifacts 15568898762 (0.5B), 15569668001 (1.5B), run 46805900698.
Count distinct generation events, not duplicated first completions. Each model:
6 initial generations + 12 repair generations = 18. 0.5B: 8 incomplete or
nonexclusive fenced Python outputs, 10 rejected imports. 1.5B: 16 fenced
output errors, 2 rejected gate calls. All 36 were rejected before grading
mathematics; both repair arms received syntax feedback instead of their
intended differential feedback. No mathematical advantage measured.

R06 uses the same six public tasks, same first output for paired repairs,
JSON gate arrays with a strict allowlist and literal integer wires. One
leading array or first complete fenced JSON block is interpreted; trailing
prose is not executed. No correction of wrong gates or wires. Same external
Qiskit fidelity oracle and actual installed QContract verification. Pinned
Qwen 1.5B control and Qwen 3B candidate. Report first admission, mathematical
repair eligibility, first and final success by arm. A model with zero
eligible repairs cannot establish an advantage. This tests mathematical
feedback after bypassing Python API authoring; it does not replace the
strict authoring test, and does not prove general AI productivity.

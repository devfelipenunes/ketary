# Parallel scientific and engineering programme — R01/R02

Frozen Alpha wheel checkpoint 7caf237e; main b32ab642. Sixteen fronts
are mapped to independent experiment jobs, with no SDK source changes.
F01–03/F09: 12 workloads, 3 repeats, prefixes 1/8/32/128/512/2048,
cold+warm cost, Python allocation and profiler; compare direct, masks,
basis, lazy and Stim. Full session parity and portable evidence.
F04–05: 600 non-cancelled Clifford+T circuits, numeric oracle and
40 profiles of packing/preparation/lowering/verification. Preserve
inconclusive and unsupported instead of calling them failures or PASS.
F06/F08: 400 three-leaf chains; cold/warm/linear, tampered evidence,
signed interface, budget and cache-clear checks.
F07: existing Lean local finite and abstract proof pilot, plus abstract
append theorem; neither establishes the Python/Rust representation.
F10–12: five standalone examples, source artifacts and 30 deterministic
repair attempts; no autonomous model call, independent pilots still open.
F13–14: baseline workflow and package inventory, no gate removals,
no publication. F15–16: methodology and manuscript draft below.

## Manuscript outline (internal draft, not publication-ready)
Research question: can explicit typed mathematical intent, frozen before
implementation, support fail-closed quantum software engineering?
Separate all-input U† B U = A from zero-input B U|0> = U|0>.
Contract-First is a workflow: specify, implement, verify, replay, then
execute under explicit scope. Report unsupported and inconclusive separately.
Prior-art review to be checked against docs/qcontract/v0-scientific-foundations.md:
quantum Hoare logic, QbC, QBricks, VOQC, stabilizer simulation and
contract-based software engineering. Do not claim novelty without review.

Existing evidence: #666 exact head 22 workflows/49 jobs; #667 35 scripted
scenarios; #668 22,300 experimental records, including overlapping subsets;
#669 1,024 signed queries, 1,100 bounded non-Clifford cases and 25 authored
scenario projects. Stim cached won every tested case in #668. Preparation
prototype reduces query cost but may lose on total cost. Numerical
comparators use tolerances; formal theorem scope is local and abstract.
Report raw measurements, versions, exact SHA, workload scope and exclusions.
Do not sum overlapping denominators. Threats: authored tasks, limited domains,
shared CI, dependency versions, reference oracle assumptions, no independent
human/agent study, no dedicated host. Public release and legal approval open.
Results from this round to be appended only after verified CI.
# H04–H10 qualification wave

Research only; no new physical submission authorized. CI runs three independent offline jobs for regression, mutation/performance, and runtime compatibility. H04 read-only usage command [QPU] USAGE FIRST BELL is restricted to the existing owner gate, on main after review. IBM job usage is not account remaining quota.

H05 preregistration proposal: pair matched identical ISA circuits, randomize arm order per basis and job with recorded seeds, keep backend and layout fixed within pairs, treat independently submitted jobs as replication units. Pilot proposal three jobs of 4 PUBs x128 shots, contingent on explicit remaining quota confirmation; no automatic submissions. Report per-job TV and parity differences; do not infer SDK effects from identical ISA.

H06: 51 interleaved measurements per width, 7 widths, warmups, exact Pauli comparison vs portable verification; replay/export timed separately. Different work, report evidence cost, not blanket performance superiority. Shared CI is exploratory.

H07: client-side Sampler compatibility on FakeManilaV2, keep existing physical API until qualified. H08: transpile 3- and 5-qubit GHZ offline, no physical GHZ. H09: exact Pauli oracle and independent replay across deterministic deduplicated Clifford mutations; distinguish contract refutation from a state change outside a single contract. H10: next candidate application Bernstein–Vazirani using admitted Clifford gates; financial amplitude estimation requires a separately scoped rotation/approximation contract and cannot be claimed from this pilot.

References: https://quantum.cloud.ibm.com/docs/en/guides/migrate-to-client-side-primitives and https://quantum.cloud.ibm.com/docs/en/api/qiskit-ibm-runtime/runtime-job-v2.

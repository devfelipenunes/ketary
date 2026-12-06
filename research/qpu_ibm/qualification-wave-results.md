# Initial qualification results and follow-up

Exact first head 002479e00a0ca24e2646ff1e20a73a9460ddef6b, workflow 47651979933, artifact 15988214606. Linux shared CI, Python 3.12.16. 646 distinct programs in the GHZ family (includes 4 unmodified baselines); QContract single-transition verdict and independent replay agreed with the Qiskit Pauli oracle for all 646: 356 PASS, 290 FAIL. Of 458 changed zero-input states, 168 passed the single transition. The other 188 cases had unchanged state and PASS. This is an intentional limitation of the property, not a verifier disagreement. Do not treat all mutations as semantic defects. A stronger state-eigen contract with n independent GHZ stabilizer generators is being qualified against statevector equivalence on the same corpus. It establishes the ideal zero-input state up to global phase, not all-input unitary equivalence or noisy hardware behavior.

Observed medians in microseconds:

| width | Qiskit Pauli check | QContract portable verification | QContract replay | export |
|---:|---:|---:|---:|---:|
|2|56.035|93.952|48.684|22.454|
|3|60.982|99.150|51.949|27.261|
|5|71.458|110.958|59.851|35.223|
|8|85.930|128.414|69.855|47.011|
|16|124.759|178.059|100.713|80.521|
|32|198.169|260.704|160.021|139.340|
|64|344.300|442.588|283.218|256.377|

51 samples per operation/width, evidence 268 bytes each; separate replay times are not a full equivalent verification benchmark. Shared-runner, not a dedicated host or a general complexity claim. The portable verification adds evidence production and internal checking. Raw measurements are in the artifact.

Runtime compatibility failed due to MissingOptionalLibraryError for Qiskit Aer; install a pinned Aer 0.18.4 only in the local compatibility job and set simulator seed. IBM local-mode docs describe the dependency: https://quantum.cloud.ibm.com/docs/en/ibm-quantum-compute/local-testing-mode . No change to core dependencies or physical runner. Actual compatibility awaits requalification.

A separate bounded Bernstein–Vazirani application suite verifies exact output bits and ancilla state across all secrets of width 2–5, with output-bit mutations and Qiskit independent probabilities. Results pending. No physical submission in either qualification round.

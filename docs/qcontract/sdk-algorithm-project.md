# QContract: verified Bernstein–Vazirani example

This installed project exercises an end-to-end ideal algorithm, not a hardware
experiment. Fix the expected data bits and ancilla phase as an immutable
contract before building the circuit. The bitwise signed Z stabilizers plus
the ancilla's negative X stabilizer characterize a unique product state.
The test suite evaluates eight secrets across three and seven data wires,
checks the numerical output against the analytical distribution, samples
only after verification, and rejects a flipped output bit.

Run the installed-wheel examples with pytest. See test_sdk_algorithm_project.py
for the complete reproducible project. The intended secret is provided to
construct the oracle and the expected contract: this evaluates verification
of an implementation, not learning an unknown secret via a black-box oracle.

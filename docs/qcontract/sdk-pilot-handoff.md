# Candidate pilot handoff — offline evidence rehearsal

This is an automated rehearsal for the developer pilot, not evidence of
external adoption. The candidate wheel and the program/contract/reference
files must be obtained from trusted sources; SHA-256 identity is not signing.

1. On Python 3.12, create a clean virtual environment. Install the audited
   core wheel with pip --no-index --no-deps and run pip check.
2. Run the installed examples in test_sdk_transfer.py with pytest installed
   in that environment. The subprocess uses the same installed wheel but
   reloads serialized data in a separate isolated interpreter.
3. Record OS, Python version, immutable candidate commit and wheel SHA-256.
4. Verify the original report, then substitute the program or change a
   verdict. The receiver must reject both. Restore the files and verify again.

Two cases: Bell state (Clifford) and T²/S equivalence with a Z transition
(mixed profile). Reports are not authorization tokens. Independent process
replay is not independent implementation or human review; the verifier uses
the qualified independent replay algorithms from the same SDK.

# Master C3 — independent R11 exact reference audit

Executed locally against downloaded #690 Linux report ZIP 15482901475, SHA256 5532a894ee66e7987d97425ab27f085c2841a245d9c629d71f9789b06c87ef25, frozen #674 commit 3c89fb1299fbbf49541a12b6eaed21caf08b8cc3. Standard library only, no SDK, Qiskit or numerical floating point. SHA256/CRC and all 25 program/contract bindings and 12 reference bindings checked. Exact column permutation and integer phase modulo eight for CX/X/T/Tdg; diagonal two-dimensional repetition-code fixtures checked via Knill–Laflamme matrix elements.

| Family | Cases | Verdicts | Exact comparisons |
| --- | ---: | ---: | ---: |
| Reversible parity | 6 | 30 | 1216 |
| Workspace phase gadget | 12 | 24 | 224 |
| Repetition-code finite error set | 7 | 7 | 664 |
| Total | 25 | 61 | 2104 |

61/61 verdicts agree: 37 PASS, 24 FAIL. Combined with previously independently recomputed R12 390/390, this accounts for the same frozen 95-case, 451-verdict corpus, not additional independent instances. Not a universal soundness proof, hardware run, general error-correction proof or independent certificate replay. No new engine functionality. Reproduce: python scripts/release/master_c3_exact_reference.py original-artifact.zip.

Q/R/V: scoped independent mathematical recomputation advanced. S: report bindings verified, certificate replay remains separate. No external peer review or controlled performance evidence.

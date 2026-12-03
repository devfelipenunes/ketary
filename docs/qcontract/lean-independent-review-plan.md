# Formal research review protocol (F14)

Status: preparation only, no external reviewer assigned and no review performed.
Alpha remains frozen at 73b6d2f38a6e743619a7c79f41ef3c7d13b97988; this research is PR #807 and is not a substitute for Alpha issue #788.

Last verified baseline f4130f646f5f7d42b9083fc870819dde6b74f917, run 47155391473, original artifact 15749294579 SHA-256 1ad6eda9dc6be18a218c554ce53d7e81f125a08aad6456a54bcf64a5911c995f. Reproduce from exact commit, pinned Lean 4.32.2, frozen core wheel d1a439909285da53cc5906c558e45f711847b1eff04eba5b0cd548f5ab33c1ab. Latest parallel candidates require their own CI before review.

Independent reviewer tasks:
1. Re-derive signed Pauli phase conventions, CX orientation and global factorization; inspect statement strength rather than theorem count.
2. Verify local and global Gaussian-integer action; audit H normalization, invertibility, and remaining complex embedding assumptions.
3. Review certificate soundness/completeness, logical budget, typed program and goal binding; distinguish PASS from replay validity and FAIL.
4. Re-derive mod-8 T exponent parity, contiguous-block restrictions and unsupported paths; reject unsupported claims of full Clifford+T verification.
5. Audit typed mask decoding, JSON canonicalization, malformed payloads, identity binding, packed bit operations; identify unproved concrete refinement.
6. Run exact-head proof pipeline, inspect all axiom reports, check trusted base and compiler boundaries; independently choose held-out tests.
7. Review timing methodology: no common workload speedup claim between typed checker and JSON replay.
8. Record name, affiliation, conflict-of-interest declaration, date, exact commit, artifact hashes, platform, methods, findings/severity, reproduction, remediation and retest.

Acceptance: independent documented assessment, no unresolved critical mathematical flaw, explicit limits and actual independent reproduction. No self-review presented as independence. No contact sent.

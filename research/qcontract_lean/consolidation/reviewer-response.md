# Independent mathematical and security review — response template

Candidate: PR #807; commit and artifact SHA-256 to be filled from final qualified manifest. Review status: NOT ASSIGNED / NOT STARTED.

## Reviewer declaration
Name / affiliation:
Research area:
Relationship to authors / financial or academic conflicts:
Date, environment, Lean version:
Exact commit, binary / wheel SHA256:
Scope accepted / excluded:

## Required reproduction
- [ ] Reproduce named proof reports and check axiom allowlist; no sorryAx.
- [ ] Independently derive signed Pauli phases and H/CX composition; inspect statement strength, singleton and bounded FAIL semantics.
- [ ] Run valid PASS/FAIL, malformed identity/trace and budget controls; select held-out cases independently.
- [ ] Assess canonical byte binding, trusted caller, launcher SHA256, parser, compiler and runtime boundary.
- [ ] Reproduce native installation and identify actual platform dependencies.
- [ ] Inspect benchmark methodology and limits; do not infer Python/Qiskit speedup from Lean-only tests.
- [ ] Record what was not reproduced and why.

## Findings
| ID | Severity | Claim / module | Reproducer / expected / observed | Evidence | Remediation | Retest |
| --- | --- | --- | --- | --- | --- | --- |
| | | | | | | |

## Assessment
Critical/high findings unresolved:
Residual limitations:
Conclusion: accepted in specified scope / accepted with conditions / rejected / incomplete.
Signature or attributed public report link:

This template is not itself a review. No external reviewer has been contacted or assigned.

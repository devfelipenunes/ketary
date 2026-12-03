# E05 source and assurance review (candidate)

Review target: integrated R05 b53be430c27ddf8cf287682499482d21eb91b4ed.
This is a separate review pass by the same engineering agent, not an
independent human audit or a security certification.

| ID | Finding | Disposition |
| --- | --- | --- |
| A1 | Nonportable Clifford session repeatedly scans and hashes the immutable program per claim, outside logical gate-visit accounting. | Optimize using already-admitted internal image routine and one digest; test count and parity. |
| A2 | Dispatcher and specialized reader hash required references before rejecting oversize/nonbytes input. | Validate typed program/plan/budget, reject raw type/size before reference admission; test early rejection and valid reference errors. |
| A3 | Logical work is not a CPU/RSS/time limit; repeated digest/canonicalization and residual scans are not strict resource accounting. | Document boundary; external process resource limits for untrusted inputs, future measured budget design. |
| A4 | Portable report authenticity and input provenance are not cryptographic signatures. | Must obtain trusted program/plan/reference/wheel identities independently. |
| A5 | Bound replay uses a verification-budget ceiling; it does not require the originally bound checkpoint interval. | Document format compatibility, not authorization; no frozen-interface change. |
| A6 | Passing a set of claims does not imply completeness for the user's intended algorithm (e.g. Ising conservation blind to phases). | E04 quality study detects signed Pauli rank/contradiction only; manual specification review still required. |
| A7 | Common model, gate set and algebra assumptions remain shared across producer/replayer; independent algorithms do not eliminate common-mode specification defects. | E01 matrix/state oracle and E03 external tableau comparison; external reviewer required. |

A1/A2 are targeted hardening changes only, preserving valid canonical evidence
and public signatures. Invalid envelope type/size takes priority over missing
references; well-formed input still requires the exact typed references.
Never treat a caller-constructed report as authorization. No unsupported
profile promoted. No release or main change. Human independent mathematical
and security review remains open.

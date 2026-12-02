# QContract release validation

QContract is an experimental local Alpha. No public registry or production
release is authorized. The repository root is not an installable package.

## Exact-head qualification

- Run the independent core tests, canonical source and wheel qualification,
  installed examples and optional interoperability checks.
- Run the optional native source/ABI and Alpha matrix qualification,
  installed API baseline, contract-family and application checks.
- Verify artifact SHA-256 and wheel RECORD, component inventories, scoped
  advisories and third-party notices. Require exact-head CI and review.
- Perform dedicated-host performance replication and independent review.
  Shared CI measurements are diagnostic, not production acceptance.

For the installation and release boundaries, read the
[local onboarding](qcontract/v0-alpha-onboarding.md),
[identity policy](qcontract/v0-local-release-identity.md),
[closure register](qcontract/v0-alpha-closure.md) and
[security policy](../SECURITY.md).

The earlier repository-wide experimental SDK regression is preserved in
Git at commit `8f5aa1c13e407be60a0b9a721a815034e1c5c877`. Its results
do not count as current QContract test coverage. Do not bypass required
checks or publish from maintenance work.


## Final local Alpha gate (R08)

Record the exact integrated commit, successful workflow IDs, wheel SHA-256
and verified RECORD from the Linux, Windows and macOS matrix. Install each
reviewed artifact in a clean Python 3.12 environment; test the independent
core without optional dependencies and the optional vector route with NumPy.
Retain source and target verification evidence, scientific result JSON and
all failed model attempts. Do not treat success of an earlier head as
qualification of a later head.

Numerical acceptance: reproduce the bounded LiH and prepared QAOA controls,
including negative results and explicit budgets. The LiH threshold is
specific to CAS(2e,4o); the vector speed ratio is workload-specific. Neither
is a universal guarantee. Keep the independent human and held-out agent
studies marked unperformed until they actually take place.

A local candidate may be reviewed only after its exact-head gate passes;
production support, public package naming, registry upload, independent
review and general productivity claims remain outside this qualification.

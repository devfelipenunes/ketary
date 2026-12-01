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

# Third-party review

QContract source is distributed under Apache-2.0; see [LICENSE](../LICENSE).
The independent Python core has zero mandatory third-party runtime
dependencies. Optional Qiskit/OpenQASM interoperability and the optional
native verifier have separate dependency and license inventories.

The canonical Alpha workflow audits the exact resolved Python and Cargo
components, known advisories, Cargo notices and wheel RECORD contents.
The separate native dependency audit remains in the maintenance candidate.
These checks are scoped metadata and advisory snapshots, not legal clearance,
complete target-linked SBOM or proof of absence of vulnerabilities.

See [release validation](release-validation.md) and
[local identity](qcontract/v0-local-release-identity.md).
Do not distribute artifacts before review and explicit release approval.
Earlier research and license observations remain available at their
original Git commits; no historical package is maintained.

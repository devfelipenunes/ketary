# QContract engineering instructions

QContract is one project with separately qualified core and optional native
profiles. The independent Python core owns immutable ProgramIR; Qiskit and
OpenQASM are optional interoperability, not the source of truth. Do not
introduce a replacement package for retired code.

## Sources and validation

- `packages/qcontract-core/`: independent core, typed contracts and bounded verification.
- `packages/qcontract-native-api/` and `packages/qcontract-native-engine/`: optional native verification and private extension.
- `research/qcontract_v0/`: core qualification; native staging and scientific research remain separate from the installed API.
- Read [the developer reference](docs/qcontract/v0-developer-reference.md),
  [local release identity](docs/qcontract/v0-local-release-identity.md) and
  [acceptance ledger](docs/qcontract/v0-acceptance-ledger.md) before changes.

Preserve immutable mathematical semantics, strict input checks, resource
bounds, exact replay, independent verification and fail-closed required
claims. No feature addition, public package naming change or release by
housekeeping. Do not silently broaden an admitted profile or treat numerical
execution as proof. Keep exact bytes and hash domains of existing evidence.

Use Python 3.12, English code and docs, exact-head CI, independent or analytic
oracles, negative controls and installed-wheel checks. Preserve source and
artifact provenance and Apache-2.0/third-party notices. Shared CI performance
is diagnostic; dedicated-host replication and independent review remain
separate gates. Do not delete required checks or bypass branch protection.
Retired components and experiments are recoverable from their pinned Git
commit; they are not part of the current installation or active SDK surface.

Use a separate reviewed PR, preserve the frozen next-version candidates,
and never publish or promote a release without explicit approval.

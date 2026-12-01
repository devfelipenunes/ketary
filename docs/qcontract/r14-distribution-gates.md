# R14 — distribution qualification contract

Status: proposal; no registry action, release authorization or public wheel yet.

## Existing source metadata inventory (reviewed on #680)

| Package source | Local distribution | Proposed distribution | Local version |
| --- | --- | --- | --- |
| packages/qcontract-core | qcontract-p02-core-local | qcontract | 0.1.0a0 |
| packages/qcontract-native-api | qcontract-p02-native-local | qcontract-native-runtime | 0.1.0a3 |
| packages/qcontract-native-engine/pyo3 | qcontract-native-alpha-local | qcontract-native-engine | 0.1.0 |

All require Python >=3.12,<3.13; the proposed coordinated version is 0.1.0a1.
Core has no mandatory dependencies, with an existing interop extra.
Runtime requires NumPy >=1.26,<3 and the engine; its existing qiskit extra
must survive. Preserve qcontract CLI, public imports and native module name.
Core and engine lack long-description metadata; all three lack project URLs.
Core lacks an explicit license-files declaration. Audit actual files, legal
rights and transitive license notices; a metadata license string is not clearance.

## Gates (fail closed)

| Gate | Acceptance | Evidence |
| --- | --- | --- |
| D0 Identity | Exact normalized names, ownership, rights, version and support policy approved | Written authorization and timestamped registry responses |
| D1 Metadata | Source metadata and built metadata agree; all internal pins exact, extras retained, no local distribution requirements, descriptions, project URLs and license files valid | Source diff, METADATA, WHEEL, RECORD, twine check output |
| D2 Build | Fresh artifacts from exact reviewed commit; CPython 3.12 Linux, Windows and macOS supported tags | Hash manifest and build logs, provenance; verify tag compatibility |
| D3 Core install | Fresh venv, offline --no-index --find-links wheelhouse, pip check; import and CLI help; native packages and NumPy absent | Installed metadata and CLI transcript |
| D4 Native install | Fresh venv, install core[native] at exact version, pip check, engine import and reference contracts | Resolver report, package inventory and oracle results |
| D5 Interop | Fresh venv, install core[interop] and combined native+interop; resolve only supported wheels | Resolver reports, Qiskit adapter and QASM smoke tests |
| D6 Negatives | Missing engine, wrong pin, corrupted bundle, unsupported Python/platform fail closed; no fallback to online index | Exit status and error evidence |
| D7 Regression | Existing qualification, reference projects, independent oracles; compare against frozen baseline without double-counting | Exact commit and wheel hashes, job links |
| D8 Release | Legal approval, explicit publication authorization, reviewed OIDC publisher and attestations | Separate protected release decision; no credentials in PR |

## Offline rehearsal protocol

Use a separately staged wheelhouse per platform. Build public-shaped candidate
wheels only after D0; do not rename existing wheel files. Collect third-party
dependencies separately with hash-locked constraints. A fixture-only resolver
test does not establish that actual binary wheels install.

For each supported platform use a clean Python 3.12 environment for each
profile, no inherited site packages. Example future commands (not presently
installable public packages):

```sh
python -m pip --isolated install --no-index --only-binary=:all: --find-links /absolute/wheelhouse "qcontract==0.1.0a1"
python -m pip check
python -I -m pip show qcontract
qcontract --help
```

Repeat with qcontract[native]==0.1.0a1, qcontract[interop]==0.1.0a1 and
qcontract[native,interop]==0.1.0a1 in separate environments. Record exact
installed distributions, CLI identity and module origin; use an installed
interpreter outside the source checkout. Verify absence of unintended native
or interop dependencies in the core-only profile. For rollback, recreate a
fresh isolated environment from retained previously qualified artifacts;
do not imply old local packages are a published previous release.

Run D3–D7 against newly built exact public-shaped wheels, not the historical
#674 wheels. Preserve the existing release rehearsal and all Alpha gates.
No release/tag/upload, name reservation, publisher configuration, engine or
public API changes are authorized by this document.

## Scientific and adoption boundaries

95 prior authored cases reproduced on frozen #674 artifacts, not 95 new
independent cases. Reference workloads are not hardware measurements.
Independent review, five consenting developer evaluations, thirty actual
model trials and dedicated-host benchmarks are still open.

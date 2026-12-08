# QContract local Alpha release identity

Engineering decision for the **local Alpha**: freeze the already-qualified
distribution names and imports instead of introducing another distribution
or alias during stabilization. Product name: QContract (Quantum
Contract-First). This is not a final public package naming or registry
decision; those require owner approval and availability/license checks.

| Profile | Local distribution | Version | Import |
|---|---|---|---|
| Independent Python core (optimized local) | qcontract-p02-core-local | 0.1.0a0+quality.unified.1 | qcontract |
| Frozen rollback and native-bundle core | qcontract-p02-core-local | 0.1.0a0 | qcontract |
| Optional native verifier | qcontract-p02-native-local | 0.1.0a3 | _qcontract_native_api |
| Private extension | qcontract-native-alpha-local | 0.1.0 | qcontract_native_alpha |

The repository root is not an installable distribution. The core has zero mandatory
dependencies, the native facade requires NumPy and the matching extension,
and Qiskit remains optional for both QContract profiles. Supported Python
range for these local builds is CPython 3.12 only. The wheel tags and
exact platform matrix define the tested operating systems and ABI scope.
The existing core CLI is `qcontract`; the optional native facade is a separate profile. The earlier preview/native distribution names and imports are historical, not installation instructions. For the proposed GitHub prerelease, prefer the reviewed independent core only; optional native distribution remains subject to its own clearance. No public registry name has been reserved.

The installed compatibility baseline, source identity gate, three-platform
matrix audit and rollback rehearsal must remain green. Do not conflate
Observable masks or native versus independent plan/verify signatures by
aliasing names. A future unification must preserve type identity, import
compatibility, installation independence and all 25 application results
at matched budgets; it is not authorized as extra Alpha functionality.

## Stop conditions before any release

Freeze one exact integrated main commit after the pending architecture,
security and resource gates. Verify artifact contents, component inventory,
scoped advisories and notices, installed API and documentation, scientific
reports and recovery. Independently review the 60 acceptance criteria and
historical mapping. Record any scope decisions; do not change an external
or partial status without evidence. Complete controlled-host replication,
independent review and five developer / 30 actual agent trials, or obtain
explicit owner-approved deferral where the existing roadmap permits it.
The local packaging dry-run does not waive external gates. Do not tag,
publish, reserve a package name, upload a wheel or announce a release
without separate owner authorization.

The optimized local recommendation is hash-pinned in [current profile](current-profile.md). The original source and wheel remain unchanged. This decision does not replace the qualified native bundle or approve a public release.

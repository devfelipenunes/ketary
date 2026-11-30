# Security policy

QContract and the historical Ketary SDK are experimental and unreleased.
Report suspected security issues privately through GitHub's private
vulnerability reporting if enabled, or request a private channel from the
repository maintainer without posting exploit details publicly.

QContract accepts bounded, versioned typed program/contract data in its
admitted profiles. Python callers, native objects and optional Qiskit/OpenQASM
interoperability are trusted; none of these is a sandbox. Use only reviewed
wheels and trusted input. In-process work and support budgets are logical
limits, not wall-clock, physical memory or RSS guarantees.

The standalone core has a fixed-worker isolated verification path with a wall
timeout and optional Linux address-space limit. It is not a sandbox or the
default protection of every call. Native Linux resource-control qualification
exercises fixed SDK workloads; it does not establish general isolation of the
native runtime. Do not expose the SDK as an untrusted multi-tenant execution
service. Unsupported, exhausted and unresolved required claims are not PASS.

CI uses read-only contents permissions and disables persisted checkout
credentials. Dependency audits are snapshots of known advisories. Before
release, review action pinning, build constraints, distributed files, notices,
provenance and artifact signing. A manifest hash is not authenticity or legal
clearance. Do not add publication credentials to PR workflows.

# ADR-V0-01 — ordinary Python API, independent canonical core

Status: proposed implementation direction; prototype only.

The owner explicitly requires ordinary Python, no new language or DSL.
New QContract circuits should be represented by immutable typed Python
data, with Qiskit as an optional adapter. Existing qualified exact
verification remains authoritative until a parity-tested lowering
bridge is available. Do not replace or change the existing public API
in this prototype.

Decisions:
- ProgramIR owns width, ordered canonical operations and wire order.
- ContractIR owns explicit scope and width-safe observables. The plan
  digest binds names and ordering; it is not a mathematical proof ID.
- JSON is data interchange, not executable source. Strict schemas,
  bounded input, duplicate-key rejection, and deterministic digests.
- The first prototype admits the eight existing canonical gates and
  only transition/state-eigen claims. The other eight contract families
  must be migrated before V0 qualification.
- Ordinary Python constructors and functions are the public direction.
  Internal Rust kernels may be retained. No source parser or DSL.
- Initial core-only tests require no Qiskit, NumPy, Rust, or cloud.

Migration gates:
1. Freeze and review the canonical representation and semantic definitions.
2. Test independent matrices, little-endian semantics and exact lowering.
3. Add all remaining domain models, reference binding and compatibility.
4. Bridge the existing packed verifier without mandatory Qiskit imports.
5. Compare every existing application and verdict at matched resource
   policy; preserve raw diagnostics and replay behavior.
6. Promote only after integrated installed-wheel qualification.

This prototype is not an independent SDK release. No claim of complete
mathematical semantics, native execution, or all-domain coverage.

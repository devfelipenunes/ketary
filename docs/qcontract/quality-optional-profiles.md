# Optional and experimental profiles

Start with the [qualified local core](current-profile.md), [root API](quality-public-api.md), and [exact signatures](quality-api-signatures.md). Python 3.12; no mandatory external dependencies in the independent core. Optional profiles are not alternate public package names.

| Profile | Entry and prerequisites | Guarantees and boundary |
|---|---|---|
| Bound SDK | `qcontract.sdk_workflow.bind` and `SDKPolicy`; core only | Scoped portable evidence for admitted properties; explicitly supported structured-T and residual routes are bounded. No arbitrary-angle/general non-Clifford verifier. |
| Explicit session | `qcontract.next_session.VerificationSession`; core, optional native by explicit policy | Experimental interface. No stable API promise; no silent native fallback. |
| Native | separately qualified local native facade and matching extension; approved NumPy and platform wheels | Ten typed domains up to 64 wires, with domain-specific limits. Native PASS is not automatically portable independent evidence. |
| Numerical execution | `ExecutionPolicy`, default sparse; optional explicit dense-vector backend uses NumPy | Logical work and support limits. Numerical samples are not mathematical or hardware proofs. |
| Qiskit/OpenQASM | optional trusted static conversion; reviewed compatible dependencies | Limited static gate subset; rejects unsupported forms; not a sandbox or universal import. |
| Beta | separately versioned experimental staged wheels | No Alpha compatibility promise beyond measured parity; not installed by default. |
| Independent Lean checker | [Linux internal qualified candidate](lean-supported-profile.md), separate executable and standard-library launcher | Ideal signed-Pauli Clifford Transition, 1–1024 wires, at most 4096 gates. No default fallback, general non-Clifford or public distribution promise; external review pending. |
| IBM QPU | offline research and separately authorized physical pilot | Ideal contracts do not prove physical correctness. No additional job without separate bounded approval. |

## Choose a workflow

For the core verification lifecycle use the [developer reference](v0-developer-reference.md). For a native bundle or interoperability examples use the [preview guide](v0-preview.md). For installation and version policy use [current profile](current-profile.md#troubleshooting). Never infer that a similarly named public package is approved.

## Evidence and failure handling

Keep required contract and program identities independent of the implementation. Treat FAIL, UNSUPPORTED, INCONCLUSIVE, mismatched evidence and unavailable native backend as not established. See [trust boundaries](sdk-evidence-provenance.md#trust-boundaries). The [security policy](../../SECURITY.md) applies. This page inventories supported boundaries; it is not complete method-level documentation of experimental modules.

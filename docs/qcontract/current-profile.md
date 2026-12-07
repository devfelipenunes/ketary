# Start here — qualified local Alpha

Status: internal qualification, no public release. The #820 runtime candidate (006e87629329bcc8b3608a7445e5ffb230ca1e9e) is the recommended frozen core. Download the audited wheel from [run 47209906746](https://github.com/devfelipenunes/ketary/actions/runs/47209906746); verify SHA-256 1295b9465324816e3130cc95ec43dbbc24b893eccad6a34cb8fbdfa157f15dcb against a trusted independent copy. See [installation](alpha-performance-first-use.md) for Windows/Linux/macOS commands. Python 3.12 only; no mandatory dependencies. Do not install a similarly named public package.

| Profile | Entry | Scope | Status |
|---|---|---|---|
| Alpha core | qcontract | static ideal Clifford signed Pauli properties; up to 1024 wires under quotas | internally qualified, local wheel |
| Bound SDK | qcontract.sdk_workflow.bind | portable evidence; bounded structured-T transition and residual equivalence | explicit opt-in, see developer guide |
| Native | qualified native bundle | ten typed families, domain-specific limits up to 64 wires | optional, separate local wheels |
| Beta | #851 | experimental staged Beta.1/Beta.2 interfaces | internally qualified, separate local wheels; not Alpha or public release |
| QPU | research/qpu_ibm | optional Qiskit/IBM research | first Bell physical pilot, not proof of hardware |

Default verification is not a general non-Clifford verifier. Unsupported and inconclusive are never acceptance. Evidence integrity is not publisher authenticity. Numerical execution is not proof.

Historical guides are retained as evidence; installation identity is governed by this page and exact qualification artifacts. Public package identity and release still require approval. External first-use study remains open.

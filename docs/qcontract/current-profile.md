# Start here — qualified local Alpha

Status: internal qualification, no public release. The #820 runtime candidate (006e87629329bcc8b3608a7445e5ffb230ca1e9e) is the recommended frozen core. Download the audited core wheel from [final main qualification 47889453616](https://github.com/devfelipenunes/ketary/actions/runs/47889453616), candidate bundle artifact 16091471603 (Linux), 16090957459 (Windows), or 16092211632 (macOS). The core bytes match historical run 47209906746; verify SHA-256 1295b9465324816e3130cc95ec43dbbc24b893eccad6a34cb8fbdfa157f15dcb against a trusted independent copy. See [installation](alpha-performance-first-use.md) for Windows/Linux/macOS commands. Python 3.12 only; no mandatory dependencies. Do not install a similarly named public package.

| Profile | Entry | Scope | Status |
|---|---|---|---|
| Alpha core | qcontract | static ideal Clifford signed Pauli properties; up to 1024 wires under quotas | internally qualified, local wheel |
| Bound SDK | qcontract.sdk_workflow.bind | portable evidence; bounded structured-T transition and residual equivalence | explicit opt-in, see developer guide |
| Native | qualified native bundle | ten typed families, domain-specific limits up to 64 wires | optional, separate local wheels |
| Beta | #851 | experimental staged Beta.1/Beta.2 interfaces | internally qualified, separate local wheels; not Alpha or public release |
| QPU | research/qpu_ibm | optional Qiskit/IBM research | first Bell physical pilot, not proof of hardware |

Default verification is not a general non-Clifford verifier. Unsupported and inconclusive are never acceptance. Evidence integrity is not publisher authenticity. Numerical execution is not proof.

For independent installation use the optimized core wheel identified above, in its own environment. For the original native bundle use the separate, already qualified baseline bundle; do not substitute the optimized core into that bundle without matched native qualification. Python 3.13 is rejected by package metadata; use Python 3.12. Historical guides are retained as evidence; installation identity is governed by this page and exact qualification artifacts. Public package identity and release still require approval. External first-use study remains open.

## Troubleshooting

If pip rejects the Python version, create a fresh Python 3.12 environment. If the wheel SHA-256 differs, stop and obtain the audited artifact rather than bypassing the check. If import or CLI resolution points at a retired/native profile, recreate the independent environment and install the exact core wheel only. If a mathematical check returns FAIL, UNSUPPORTED or INCONCLUSIVE, do not execute on the strength of that report; inspect the admitted scope and budget in the developer guide. Never treat evidence identity as publisher authenticity.

Version policy: the optimized local core is 0.1.0a0+quality.unified.1, experimental and not a stable API promise. The original 0.1.0a0 remains the immutable rollback version. Beta wheels are separate. Do not claim public registry availability, a coordinated public version or support for other Python versions until the release decision is recorded.

For the supported root exports, methods, CLI and executable examples, see [public API inventory](quality-public-api.md).

See [optional and experimental profiles](quality-optional-profiles.md) for prerequisites, routing and failure boundaries. See [closure decision and remaining gates](alpha-ten-round-closure.md).

## Rollback and native baseline

The original `qcontract_p02_core_local-0.1.0a0-py3-none-any.whl`, SHA-256 `1295b9465324816e3130cc95ec43dbbc24b893eccad6a34cb8fbdfa157f15dcb`, is preserved at [run 47889453616](https://github.com/devfelipenunes/ketary/actions/runs/47889453616), artifact 16091471603 (Linux), 16090957459 (Windows), or 16092211632 (macOS). Create a separate clean venv; do not mix profiles or reuse a version with different bytes. Existing original science and native-bundle artifacts retain their original identity. No new physical job or public release is authorized.

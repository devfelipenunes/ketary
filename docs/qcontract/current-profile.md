# Start here — qualified local Alpha

Status: internally qualified optimized local Alpha, no public release. The recommended independent local wheel is `qcontract_p02_core_local-0.1.0a0+quality.unified.1-py3-none-any.whl`, SHA-256 `0804fe690587a3bbd13c506bc251202a8ce4677ca2f90e6ed7e81df8f6f05a26`. Reproduction source: integrated commit 9f4f81e60ec2ac294074a48bb519862bfe5c02e5 and #875 [exact-head matrix run 47968742775](https://github.com/devfelipenunes/ketary/actions/runs/47968742775), matrix artifact 16127347093. All three platform builds had identical normalized bytes, all 46 members matched, and rollback passed. Obtain the wheel through an authorized local handoff or reproduce it from a reviewed checkout containing the deterministic builder using the [local build instructions](alpha-performance-first-use.md); verify its SHA-256 against the reviewed identity before installing. Python 3.12 only; zero mandatory dependencies. The original #820 core remains the rollback and native-bundle baseline, not the optimized independent recommendation.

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

# Lean independent verifier v1 — local source-build candidate

Internal qualification only until #788 independent review and explicit owner support approval. No hosted or redistributed checker binary is authorized by this guide. This is the proposed first support route; not a stable release.

## Prerequisites

Use Ubuntu 22.04 x86-64 (the qualified CI environment), Bash, Python 3.12, standard GNU utilities including strip and sha256sum, and the independently obtained upstream Lean toolchain `leanprover/lean4:v4.32.2` (compiler commit f3b06c705e6c85f5314019d5d3baab0fec5b580c). Use the upstream [Lean installation instructions](https://lean-lang.org/install/); this repository does not redistribute the toolchain. Select the exact passing source commit, not a mutable branch. No QContract SDK or Mathlib dependency is needed for the independent consumer.

## Build locally

From the repository root, with the pinned Lean toolchain selected and trusted on PATH:

```bash
bash research/qcontract_v0/build_lean_source.sh /absolute/path/to/new-build
```

The build directory must not exist. The script verifies all 27 source blobs against the maintained-source inventory, compiles the 12 executable dependency modules, links and strips the native checker, and compares its digest with the qualified pin. It also records the compiler version, link map and final SHA-256. It never downloads an executable or silently updates a mismatched pin. Any failure leaves a partial directory; use a new directory for a retry. CI uses the same compile/link commands on the staged source and separately audits the eight additional mathematical modules. A local build is not an independent mathematical review or a guarantee across arbitrary environments.

## Verify a certificate

```bash
python3 -I research/qcontract_v0/lean_acceptance_cli.py --version
python3 -I research/qcontract_v0/lean_acceptance_cli.py \
  --binary /absolute/path/to/new-build/native-build/qcontract-verify \
  --expected-binary-sha256 bc76babf1e9faa005fff0914b505747a53c217ccff9f7ec39888b13cb7e03a73 \
  program.json claim.json certificate.json
```

Use independent trusted expected program and claim bytes, and a certificate for that exact pair. The expected digest must come from the reviewed release identity, not an untrusted binary. Keep the installation immutable. A valid PASS exits 0, a valid FAIL exits 1, invalid/exhausted/unavailable exits 2. No fallback. The target is bounded signed-Pauli Clifford Transition, 1–1024 wires and at most 4096 gates; no other mathematical domain, hardware behavior or alternate transport is covered.

## Support and redistribution

Source-build-only is the proposed initial support route, not approval to redistribute the executable. The root project LICENSE is Apache-2.0; confirm rights and applicable notices for the exact source before publication. The #882 inspected linker map includes static GMP, libuv and C++ runtime objects. LGPLv3 obligations must be addressed before redistributing combined binaries; source-build-only does not automatically satisfy every possible distribution obligation. Retain the exact reviewed source identity, upstream toolchain identity, independent reviewer findings and explicit owner decision. See [promotion decision](lean-promotion-decision.md) and [review packet](lean-review-packet.md).

For rollback, retain the previous trusted source checkout and qualified artifact identity. Do not bypass a digest or verification failure.

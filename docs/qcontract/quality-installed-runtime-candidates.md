# Installed candidate qualification — performance #863

This is a staged, separately versioned experiment, not an Alpha runtime change or distribution. The baseline is the frozen core source; the exact original normalized wheel digest remains in current-profile.md. Newly built wheels have separate hashes, not assumed byte-identical to the historical wheel.

Two candidates: sparse-mask replay transpose (#869; #870 public-path result) and typed ProgramIR canonical serialization. The latter encodes only the validated gate names, wire integers, width and fixed ASCII keys; generic canonical JSON remains unchanged and subclass serialization falls back to the existing encoder. Preserve exact bytes, SHA-256 identity, wire order and schema. No global memoization or proof-path coupling.

Local exploratory Python 3.13.5 (unsupported), direct frozen wheel SHA-256 verified:
| Wires/gates | Baseline JSON median | Prototype median |
|---|---:|---:|
| 64/512 | 0.2534 ms | 0.1411 ms |
| 1024/4096 | 2.2214 ms | 1.1984 ms |
| 1024/30000 | 19.6873 ms | 10.8264 ms |

21 interleaved repetitions per cell; exact bytes matched. The result does not establish supported-interpreter or end-to-end gains. The CI stages actual wheels: baseline, replay-only, serialization-only, combined on Linux; baseline and combined on Windows/macOS. Three randomized process-order sessions, 21 samples per measured phase, exact identity/evidence and fail-closed controls, canonical comparison including 100,000 gates, existing installed preview regression suite on baseline and combined. Record adverse measurements. No publication and no automatic merge of staged code into packages/qcontract-core.

Architecture simplification continues in #870; do not combine with these performance changes before independently qualifying each.

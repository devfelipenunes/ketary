# Replay transpose candidate — #863

The #868 shared-runner profile for 1024 wires / 64 claims / 1088 gates reports portable verification 19.596 ms, independent replay 14.307 ms, nonportable verification 3.278 ms (11 interleaved samples, medians). Private table replay and JSON encoding dominate the profiled portable call. Do not add separately timed overlapping phases.

Hypothesis: when transposing Pauli masks into claim columns, visit set bits for sparse masks rather than scan all wires; keep dense scanning. No change to independent local polynomials, gate traversal, unpacking, checkpoint or verdict semantics. Prototype replaces only the private preparation loop in a detached callable; no runtime edit.

Exploratory local Python 3.13.5 (unsupported) directly loaded frozen wheel hash 1295b9465324816e3130cc95ec43dbbc24b893eccad6a34cb8fbdfa157f15dcb. 21 interleaved repetitions, direct private routine, equal signed outputs and checkpoint sequences:
| Wires / claims | Masks | Baseline ms | Prototype ms |
|---|---|---:|---:|
| 8/1 | sparse | 0.0186 | 0.0187 |
| 64/8 | sparse | 0.1591 | 0.1371 |
| 256/32 | sparse | 0.9512 | 0.5631 |
| 1024/64 | sparse | 5.7558 | 2.2379 |
| 1024/64 | dense | 27.4181 | 27.7352 |

This is not supported Python qualification, end-to-end improvement, or a dedicated benchmark. The new CI candidate uses Python 3.12, 31 interleaved repetitions across eight cells, signed and checkpoint parity including refusal controls, and publishes raw samples. Do not modify Alpha until supported results, public parser/bytes/quotas and full regression qualification justify it. Record unfavorable cells. No additional dependency.

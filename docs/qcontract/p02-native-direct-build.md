# P02 direct native build — integration draft

Prior canonical checkpoint #663, 2695b61bd73f07a612c59b33d4a8b16ed80af8e8:
14/15 workflows passed. Alpha stopped at OSV classification of two newly
named private local distributions (no advisory IDs found in the queried
scope). Fix the exact allowlist without weakening unknown-package rejection.
Subsequent checkpoint f89e7e3dd9d2c0fd2571d642927ddbe4347cdcc9 reached
modular-project verification after OSV, then failed at a remaining import
of Named from the public core. Fix that consumer in this branch.

## R49–R53

Track all 32 selected native runtime modules in the actual private package
source tree, alongside the facade, stub, marker, license and readme.
The previous extraction is retained only as an exact byte comparison oracle.
The normal Alpha build generates integrity metadata, then builds directly
from tracked source; clean-copy staging copies those files without rewriting
source. A mismatch against the reference extractor blocks the build.
The canonical source gate checks the exact file closure, independent source
and runtime hashes, the two installed profiles and exact direct-build wheel
identity against the qualified bundle. The native extension still follows
its separate locked Rust build and ABI gate.

The original runtime_sources and research import adapters remain in the
repository for regression and independent parity. This is not final removal
of duplicated research source. Do not claim their removal or change math
or wire digests. No old public namespace is installed. The original
60 acceptance dispositions remain unchanged (14 verified, 39 partial,
2 pending, 5 external). No public release, tag, registry claim or main merge.

## R54

The direct-build branch requires exact-head workflow evidence. No approval
based on intermediate results, and no reduced tests. Review failed tests
before consolidation. Controlled-host performance and independent human/
agent pilots remain external gates.

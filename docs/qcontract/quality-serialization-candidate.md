# Typed serialization experiment (#863)

Compare the existing canonical ProgramIR JSON encoder against a detached specialized encoder limited to validated immutable ProgramIR objects, closed gate identifiers and bounded integer wires. Twelve cells, 2/64/1024 wires and 0/64/4096/100000 gates, 21 interleaved samples, exact canonical bytes, roundtrip and SHA-256 parity; separate tracemalloc peak (not RSS). No modification of the generic canonical parser/encoder or runtime. Report regressions, memory and actual timing before proposing promotion. Shared runner only.

## Observed result

Original exact head 065bcf417d15f11d0fd66fc756dbc386d2d85097, run 47914696428, job 146961274237, artifact 16102024678: all twelve configurations passed canonical byte/hash/roundtrip controls; 1024 wires/100000 gates median reduction 56.08%, tracemalloc peak 31993236 to 13209627 bytes (58.71% reduction). Shared CI, not process RSS. #871 separately qualifies installed runtime candidates. The merge resolution preserves both benchmark jobs and does not duplicate the production implementation.

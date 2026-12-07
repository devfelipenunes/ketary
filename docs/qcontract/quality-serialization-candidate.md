# Typed serialization experiment (#863)

Compare the existing canonical ProgramIR JSON encoder against a detached specialized encoder limited to validated immutable ProgramIR objects, closed gate identifiers and bounded integer wires. Twelve cells, 2/64/1024 wires and 0/64/4096/100000 gates, 21 interleaved samples, exact canonical bytes, roundtrip and SHA-256 parity; separate tracemalloc peak (not RSS). No modification of the generic canonical parser/encoder or runtime. Report regressions, memory and actual timing before proposing promotion. Shared runner only.

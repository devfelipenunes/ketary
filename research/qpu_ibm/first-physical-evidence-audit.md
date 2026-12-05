# First matched physical Bell pilot — evidence audit

Status: exploratory, single physical job; not a hardware-performance or SDK-superiority claim.

## Provenance

- Exact source commit: cf3ed633a29458e3121c39b55583a6d72981fc68.
- [Physical workflow](https://github.com/devfelipenunes/ketary/actions/runs/47439751648); [artifact](https://github.com/devfelipenunes/ketary/actions/runs/47439751648/artifacts/15897930221).
- IBM job dc9k1ig6hquc73a66vk0, ibm_fez, 2026-12-04.
- Artifact qpu-evidence.json SHA-256: 80ccc6af5e93e264da3960648cdc9730a7249a71f9777b7c8eff0d85b01f1bbd.
- One job, four PUBs, 128 shots each, 512 shots total. No new QPU submission in this audit.
- Contract replay digest for verified arm: adceec8b5f7dbaf6c3aca4bd0a29ba354938fd0da62e990c54ded2436e932c2e.

## Observations

Counts are in classical bitstring order, not interpreted as independent gate failures.

| Basis | Arm | 00 | 01 | 10 | 11 | Even parity | TV to ideal | Stabilizer | 95% Wilson interval (stabilizer) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| Z | Qiskit | 62 | 7 | 8 | 51 | 113/128 | 0.1171875 | 0.765625 | [0.6313, 0.8554] |
| Z | QContract | 64 | 1 | 2 | 61 | 125/128 | 0.0234375 | 0.953125 | [0.8667, 0.9840] |
| X | Qiskit | 54 | 5 | 1 | 68 | 122/128 | 0.078125 | 0.90625 | [0.8030, 0.9567] |
| X | QContract | 62 | 3 | 0 | 63 | 125/128 | 0.0234375 | 0.953125 | [0.8667, 0.9840] |

Each arm used identical matched logical and ISA circuits and layout per basis, checked by the pilot before submission. All four circuits report depth 8, six RZ, three SX, one CZ, two measurements and one barrier. The difference in measured outcomes does not establish a QContract effect; the hardware is executing identical circuits.

Exploratory two-sided Fisher exact tests of parity counts (assuming independent shots): Z p=0.005666805288323827; X p=0.499952752557224. These are post-hoc descriptive tests, not a pre-registered hypothesis test. Within-job dependence, execution order, drift, shot-level effects and lack of independent jobs limit inference; even a small p-value does not establish SDK causality. Wilson intervals have the same independence limitation.

The single classical timings were 119406 ns for Qiskit construction and 2092316 ns for QContract construction + verification + replay + export + checks (~17.52x). The operations differ; neither a fair speed benchmark nor a QPU runtime measurement. The baseline does not request a contract. Physical parity is not full quantum-state fidelity.

## Recompute (offline)

Download the original artifact and verify its SHA-256 before reading. For each record with counts c, N=sum(c.values()), compute even parity p=(c.get("00",0)+c.get("11",0))/N, stabilizer=2*p-1, TV=0.5*sum(abs(c.get(k,0)/N - ideal.get(k,0)) for k in union of supports). In an optional local SciPy environment, reproduce the exploratory tests:

    from scipy.stats import fisher_exact
    print(fisher_exact([[113,15],[125,3]]).pvalue)
    print(fisher_exact([[122,6],[125,3]]).pvalue)

## Next gates (proposed, not executed)

1. Reconcile reported IBM usage from job metrics and remaining quota before any further submission. The artifact does not contain actual usage or calibration metadata.
2. Capture calibration, backend version, compact layout, transpiled circuit hashes, execution order and runtime usage for future jobs.
3. Pre-register a paired, randomized-order, independently repeated protocol across jobs and optionally backends. Same-ISA replicates are a compatibility/reproducibility control, not a superiority experiment. Treat jobs as the replication unit.
4. Separate matched classical benchmarks for construction, contract verification, replay, and export; report distributions and machine/environment metadata rather than single timings. Use fault-injected programs to assess verification benefit.
5. Qualify the next runtime API offline; the physical log warns of future SamplerV2 removal. Do not migrate or resubmit until verified.
6. Expand to GHZ and admitted contract families only after quota and evidence gates. Independent review remains open.

No Alpha/core change, no release, no new hardware consumption. The observations are consistent with successful physical interoperability, not a proof that the SDK improves quantum hardware accuracy.

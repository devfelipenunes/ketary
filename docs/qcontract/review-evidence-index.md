# Review evidence and independent review handoff

Internal qualification only; source code and numerical reference are not a human audit. Public release is not authorized. Frozen Alpha source 006e87629329bcc8b3608a7445e5ffb230ca1e9e; wheel SHA-256 1295b9465324816e3130cc95ec43dbbc24b893eccad6a34cb8fbdfa157f15dcb.

| Evidence | Exact source | Run / artifact | Scope |
|---|---|---|---|
| Physical Bell | cf3ed633a29458e3121c39b55583a6d72981fc68 | [47439751648](https://github.com/devfelipenunes/ketary/actions/runs/47439751648), 15897930221 | 1 job, 512 shots, identical matched ISA |
| GHZ defects, BV | 4a2bc7dda085119f80b6ae5aa884ddc52f97be7a | [47654001109](https://github.com/devfelipenunes/ketary/actions/runs/47654001109), 15989477633 | 646 programs, 458 changed states, 168 single-claim misses, zero full-stabilizer misses; 60 BV secrets, 256 output mutants |
| Structured T | 0fa997da8fba829e11cf75ad33e9a74ecd31d67d | [47845019601](https://github.com/devfelipenunes/ketary/actions/runs/47845019601) | 864 property cases, 72 PASS, 792 FAIL, four boundary controls |
| Application portfolio | 329f3cd6b1e1df263df147221b949ba77204de9f | [47850432255](https://github.com/devfelipenunes/ketary/actions/runs/47850432255), 16072507711 | 12 intents, 24 cases, three scope controls |
| Architecture | same | same, 16073587005 | 39 modules, 139 static edges, one lazy cycle, 573224 installed bytes |
| Benchmark smoke | 0a4fcceedabd9e5634376865168a744dd846cf9c | [47854724868](https://github.com/devfelipenunes/ketary/actions/runs/47854724868) | Qiskit/Stim/QContract, 2/8 wires, five repetitions; shared CI |
| Beta variants | 9fbf4f62e1be1448e9de4e5611c4719bf8a1583d | [47856070537](https://github.com/devfelipenunes/ketary/actions/runs/47856070537) | 19/19 jobs, per-platform compatibility ledgers matched |

Artifact links can expire; no claim that all archives remain downloadable. First physical evidence JSON SHA-256 80ccc6af5e93e264da3960648cdc9730a7249a71f9777b7c8eff0d85b01f1bbd (not ZIP hash). Preserve original evidence separately. Do not sum overlapping corpora or variants into distinct algorithms. Qiskit dense checks use numerical tolerance; they do not substitute for a proof.

## Reproduction without IBM credentials
Use Python 3.12, exact source checkout for each row, install local core and pinned Qiskit 2.6.2, run scripts under research/qpu_ibm. For benchmark additionally use Stim 1.15.0. Architecture smoke requires its own environment without Qiskit/NumPy. Beta staging is in research/qcontract_v0; follow exact workflow. Physical audit can be checked from retained JSON without a new submission.

## Independent reviewer checklist
- Verify ideal semantics and signed Pauli conventions, endianness, global phase and resource scope.
- Inspect independence of producer/replay and shared assumptions. Tamper with program/contract/evidence; require fail-closed outcomes, not acceptance of a valid FAIL.
- Reproduce positive and negative corpus, review held-out counterexamples and unsupported controls. Do not derive the intended property from the implementation under test.
- Inspect trusted input policy, logical work vs OS resources, provenance, artifact hashes and license notices.
- Check experimental denominators, identical physical ISA, shared-runner limitations and incomplete external validation.
- Record reviewer identity/consent, exact revision, environment, findings, severity, reproduction and disposition; no reviewer result until actual review.

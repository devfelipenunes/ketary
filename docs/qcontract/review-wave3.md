# Review wave 3 — verified results and historical disposition

Baseline main d9795af42abb744adfc8b5d368183794b3702f1a. #849 merged after three green workflows. Research only, frozen Alpha unchanged.

## Internal acceptance
- Non-Clifford portfolio: 12 named intents, 24 cases, 12 PASS and 12 FAIL, three scope checks; dense oracle agreement. This is not 12 complete independent algorithms. Previous 864 structured-T property cases are a separate matrix. [Exact-head run](https://github.com/devfelipenunes/ketary/actions/runs/47850432255), application artifact 16072507711.
- Architecture: 39 Python modules, 139 static dependency edges, 573224 installed distribution bytes (not compressed wheel size), 12 top-level exports. Static SCC authoring_pilot/contracts; the reverse imports in ContractIR.states/transitions are method-local. Not an eager initialization cycle. No urgent runtime fix. Dependency-free installed smoke PASS. Artifact 16073587005.
- Proposed Beta simplification: place canonical observable coercion and Claim construction in contracts.py; keep authoring_pilot.transition/state_eigen as compatibility wrappers and route classmethods to canonical helpers; preserve Claim types, digest and exception semantics. First require exact compatibility of signatures, annotations, order, invalid inputs, serialized bytes, public symbols and independent replay. No implementation in Alpha. Distinguish proof diversity from duplication.
- Documentation: canonical profile and first-use smoke integrated. Human evaluation remains open, as does audit of every historical command.
- Physical: first job 2 seconds reported usage; balance/rotation and physical budget still unconfirmed. No new physical jobs.

## Final disposition audit (#843)
Seven remaining historical PRs contain unique files absent from main. They are not merged runtime features. Recommend evidence-only closure after this index is integrated, keeping refs and original CI; do not erase branches or imply successful experiments without qualification. #832 is active Beta installed candidate; leave it open and qualify separately.

| PR | Immutable head | Disposition |
|---|---|---|
| #807 | 230b892b4ea757086b27a3769e4bcd1a39d1a466 | Separate Lean soundness research, 58 changed paths; preserve external proof work and review |
| #810 | d2951839d9acc841c8d52edf579dcb94e1626ee5 | Memory/binary/worker diagnostics; absent research script; archive |
| #811 | ded6f5d18850f79acc92b9b058eb362681e7372d | Parallel performance diagnostics; absent standalone runner; archive |
| #812 | b591b3fc1ea4c2293fd2a3a00ca9a5cb3cf6f739 | Direct producer prototype and competitor comparison; archive |
| #813 | fa1a8a6a5fc516c40d3a18b6b6856d13e4db458f | Resource and bounded workers diagnostics; archive |
| #815 | 1d7c867b219c551b535159aefca9fac78f2d0869 | Binary codec boundary research; archive |
| #818 | 69eecb6d933f5afecc2fae128a62362059eaf466 | Lean interop evidence and lifecycle; lifecycle script identical in main, other files unique; archive without claiming full integration |
| #832 | ea504f799700cc58197b0d9475c5989504398799 | Active installed experimental Beta candidate |

Original sources remain addressable at https://github.com/devfelipenunes/ketary/tree/<head>; PRs retain original CI links. Some artifacts may expire; reproduce from exact source. Closing evidence-only PRs does not establish independent review. The previous eleven closures are recorded in review-wave2.md.

## Benchmark execution
New runner review_dedicated_benchmark.py has a shared-CI smoke and separate operator-attested dedicated mode. Install reviewed wheel in a fresh Python 3.12 environment, install reviewed pinned Qiskit/Stim, check dependencies and invoke:
```sh
python research/qpu_ibm/review_dedicated_benchmark.py --dedicated-host-ack --wheel /path/to/audited.whl --expected-wheel-sha256 1295b9465324816e3130cc95ec43dbbc24b893eccad6a34cb8fbdfa157f15dcb --session 1 --output session1.json
```
Repeat sessions 2 and 3 independently. Initial runner covers one GHZ transition across eight widths, not full gate/claim matrix or RSS isolation. Preserve raw timings and environmental metadata. Never interpret prepared Stim query vs evidence-producing QContract as equal work. Dedicated host is still unavailable; smoke is only a qualification of the runner.

# Review wave 1 — architecture, PR disposition and experimental plan

Baseline main 2f5b5404320d8615796b30afcf10f63844e86713, after #839. Issues #840–846. No core change.

## Architecture inventory
39 Python modules plus py.typed in packages/qcontract-core/src/qcontract; 12 symbols in __all__. Default public entry is preview.py → engine_selection; bound flow is sdk_workflow → sdk_session; compact/specialized/portable evidence paths and independent replay are deliberately distinct. Numerical backends are reference_backend and sparse_backend, not proofs. Native facade/extension are separate package trees. Next-session, experimental_binary, experimental_replay_pool and QPU research are not stable interfaces. Preserve independent checker separation; first audit candidate duplication at dispatch/adapter edges, not proof kernels. Next step AST import graph, import latency and installed-wheel metrics; no cycle or redundancy claim until measured.

## PR disposition (provisional)
20 open PRs at initial inventory. #839 integrated this wave. #832 active Beta installed candidate; rebase/qualify separately. #823–829 candidate superseded by #831 (integration body records #823–830); #809/#814/#817/#819 candidate superseded by #820 (integration body records their inclusion). #807/#810–813/#815/#818 preserve evidence and review unique diff against successor before closure. No branches deleted or PRs closed on title alone. Exact ancestry/file comparisons remain a gate.

## Non-Clifford portfolio
Structured-T handles one contiguous diagonal T/Tdg block between Clifford sections, not general interleaved T. Start with exact signed Pauli transitions and independent dense conjugation oracle in review_nonclifford.py. 864 property cases planned; variants are not distinct algorithms. Four negative boundary checks. Next 12 distinct intents: phase kickback; T phase parity; T cancellation; T synthesis of S; two-wire diagonal phase; controlled-S decomposition; two-qubit discrete QFT; inverse QFT fragment; reversible AND/Toffoli; small Grover oracle; phase estimation with exact discrete eigenphase; arithmetic carry. Admit only supported routes; arbitrary angle QFT, non-diagonal interleaving and approximate obligations may be blocked. Separate semantic tasks from fixtures.

## Dedicated benchmark protocol
Reuse #100/#507 and qualify_defects.py as initial reference. Freeze wheel and dependency hashes, CPU affinity, CPU model, RAM, OS, governor, load and machine ownership; 3 independent sessions, >=30 interleaved samples, matched property/width/gate/claim count, separate construction/verification/replay/export and peak RSS. Compare Qiskit and Stim; include 2–1024 widths and negative controls. Shared CI cannot substitute. Dedicated machine unavailable in this wave; no measurements claimed.

## Physical replication
#839 enables owner-only read-only usage of existing Bell job. Current account remaining quota still requires confirmation. No additional physical jobs in this wave. Pre-register randomized paired Bell replication, calibration and usage evidence, then GHZ and client sampler; separate authorization required.

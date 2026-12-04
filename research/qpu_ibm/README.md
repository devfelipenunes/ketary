# IBM QPU research pilot (QPU01–06)

Experimental research outside the Alpha package. No change to the verification engine, published API, or mandatory dependencies. The authoritative ProgramIR is checked and replayed before export through the existing optional Qiskit adapter; the round trip and independent Qiskit construction are compared. The admitted contract covers a specific ideal Pauli transition, not every property of the compiled circuit or its hardware execution.

| Front | Pilot | Acceptance |
|---|---|---|
| QPU01 | Auth/discovery | Owner-only issue or manual main workflow after review and key rotation; no submission |
| QPU02 | Adapter bridge | ProgramIR roundtrip, replay and ideal state equivalence |
| QPU03 | Offline | Bell/GHZ widths 2,3,5 in X/Z bases; seeded 1024 shots each |
| QPU04 | Physical | Explicit owner issue or local opt-in; one matched Bell job, 4 circuits x 128 shots |
| QPU05 | Comparison | Same logical circuit and independent Qiskit baseline; TV distance and stabilizers |
| QPU06 | Evidence | JSON counts, shots, evidence digest, job ID, compiled depth/gates/layout |

## Reproduce
Python 3.12; from the repository root:
    
    python -m venv .venv
    source .venv/bin/activate
    python -m pip install ./packages/qcontract-core 'qiskit==2.6.2'
    python research/qpu_ibm/pilot.py --mode offline

Offline runs never load the IBM client or read credentials. After PR review and merge, manually dispatch QContract IBM QPU research on main, selecting discover. Rotate previously exposed keys and use repository secrets. No PR job receives secrets. The discovery job only lists hardware, and publishes only names, sizes and operational status. The external dependencies are version-pinned at top level, not fully locked; review supply chain before authenticated operation.

## Controlled issue execution

After the workflow is merged, an issue opened by the repository owner (numeric ID 81275678) with exact title \`[QPU] DISCOVER\` triggers authentication only. The event must originate on main from that owner; edits, reopenings, other authors, PRs and reruns cannot submit physical jobs. No issue body or arbitrary title is passed to the shell. The only physical commands are \`[QPU] BELL ibm_fez QUOTA-ACK\`, \`[QPU] BELL ibm_kingston QUOTA-ACK\`, and \`[QPU] BELL ibm_marrakesh QUOTA-ACK\`. Use only after discovery succeeds and the owner explicitly confirms quota and backend. One physical job per initial issue run; separate new issues can still request separate jobs, so do not duplicate an issue. Physical jobs share a concurrency group (one running and one pending; GitHub may replace a pending run). No automatic retries; a pending receipt and logged job ID aid recovery. This is not a strict account-level cost cap or exactly-once guarantee across duplicate requests. If a job ID is missing after submission failure, check IBM history before any new request.

For local execution after offline and discovery gates, check current plan quota and backend status manually, install qiskit-ibm-runtime==0.51.0 in the venv, set environment variables securely and explicitly invoke:

    python research/qpu_ibm/pilot.py --mode physical --backend ibm_fez --acknowledge-quota

No retries. Save the job ID if result retrieval fails; do not resubmit automatically. Shot count is not a guaranteed time or cost cap. Review the IBM quota first. The physical experiment is a proposed pilot, not qualified hardware evidence. The ideal contract proof does not certify transpilation, measurement or noisy hardware; additional calibration metadata, replication, independent review and multi-backend replication are required before strong experimental claims.

## Matched Bell comparison
Two independent construction routes: Qiskit-only and QContract verified ProgramIR exported to Qiskit. Same logical circuit and equal transpiled circuits/layout per basis required before submission; same backend, seed and optimization level; four PUBs in counterbalanced arm order (Z: baseline then verified; X: verified then baseline), 128 shots per PUB, 512 total. Compare raw counts, TV distance to the ideal distribution and between arms, parity stabilizers and individual 95% Wilson intervals. These intervals assume independent shots and are not a test of equivalence. The single-call classical timings cover different work and are not a speed benchmark. No claim that QContract improves QPU speed or fidelity; it adds mathematical checks before execution. Offline qualification includes a synthetic topology and matched sampling, not real-device validation. One physical job only after successful discovery and quota authorization.

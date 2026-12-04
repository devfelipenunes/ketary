# IBM QPU research pilot (QPU01–06)

Experimental research outside the Alpha package. No change to the verification engine, published API, or mandatory dependencies. The authoritative ProgramIR is checked and replayed before export through the existing optional Qiskit adapter; the round trip and independent Qiskit construction are compared. The admitted contract covers a specific ideal Pauli transition, not every property of the compiled circuit or its hardware execution.

| Front | Pilot | Acceptance |
|---|---|---|
| QPU01 | Auth/discovery | Manual main-only GitHub workflow after review and key rotation; no submission |
| QPU02 | Adapter bridge | ProgramIR roundtrip, replay and ideal state equivalence |
| QPU03 | Offline | Bell/GHZ widths 2,3,5 in X/Z bases; seeded 1024 shots each |
| QPU04 | Physical | Explicit local opt-in; one Bell job, 2 circuits x 256 shots |
| QPU05 | Comparison | Same logical circuit and independent Qiskit baseline; TV distance and stabilizers |
| QPU06 | Evidence | JSON counts, shots, evidence digest, job ID, compiled depth/gates/layout |

## Reproduce
Python 3.12; from the repository root:
    
    python -m venv .venv
    source .venv/bin/activate
    python -m pip install ./packages/qcontract-core 'qiskit==2.6.2'
    python research/qpu_ibm/pilot.py --mode offline

Offline runs never load the IBM client or read credentials. After PR review and merge, manually dispatch QContract IBM QPU research on main, selecting discover. Rotate previously exposed keys and use repository secrets. No PR job receives secrets. The discovery job only lists hardware, and publishes only names, sizes and operational status. The external dependencies are version-pinned at top level, not fully locked; review supply chain before authenticated operation.

Physical execution is not exposed in CI yet. After offline and discovery gates, check current plan quota and backend status manually, install qiskit-ibm-runtime==0.51.0 in the venv, set environment variables securely and explicitly invoke:

    python research/qpu_ibm/pilot.py --mode physical --backend ibm_fez --acknowledge-quota

No retries. Save the job ID if result retrieval fails; do not resubmit automatically. Shot count is not a guaranteed time or cost cap. Review the IBM quota first. The physical experiment is a proposed pilot, not qualified hardware evidence. The ideal contract proof does not certify transpilation, measurement or noisy hardware; additional calibration metadata, confidence intervals, independent review and multi-backend replication are required before strong experimental claims.

# Independent reviewer handoff — QContract candidate

Status: prepared, not externally reviewed. The reviewer must be independent
of the producing engineering agent. Do not record a participant or approval
without actual evidence. The immutable candidate and the exact qualified
wheel must be specified before a review starts.

## Evidence available for review

| Evidence | Source |
| --- | --- |
| Frozen Python API and v1 compatibility | #772 / #774 |
| Offline installation and transfer | #773 / #774 |
| R05 integrated source | b53be430c27ddf8cf287682499482d21eb91b4ed |
| E05 qualified source | e0220fe3ccbc83cf2529727c30f904e60f109813 |
| E05 Alpha CI | 46914684367 |
| E05 scientific regression | 46914684389 (25/25) |
| E01/E02 differential mutation corpus | #779 (3072 distinct pairs, 224 all-input decisions) |
| E03 matched scaling baseline | #780 |
| E04 state-eigen rank audit | #781 |
| O01/O02 candidate evaluation | #789 / #790 (qualification pending) |
| O03 dependency witness research | #791 |
| O04 preflight candidate | #792 (qualification pending) |

## Review checklist

- Re-derive signed Pauli conjugation for every supported gate, including Y
  phase and CX orientation; check producer/replayer assumptions.
- Verify state-eigen vs all-input transition semantics. Check exact
  up-to-phase equivalence and explicit strict-phase rejection.
- Challenge single contiguous T-block and residual-equivalence admission,
  especially unsupported mixed/non-Clifford inputs.
- Review bit-sliced propagation independently, including signs, sparse
  and dense masks, thresholds, width bounds, and preserved logical quotas.
- Confirm that evidence binds all program/contract/reference identities;
  verify tamper, partial, exhausted, and substitution controls.
- Review canonical serialization, limits and preflight ordering. Attempt
  pathological but bounded inputs under process isolation; distinguish
  logical work from time/RSS measurements.
- Review contract completeness limitations and signed Pauli rank/witness
  assumptions; independently reproduce positive/negative controls.
- Re-run selected installed-wheel examples and comparison scripts from
  immutable inputs; preserve discrepancies and limitations.

## Review record (blank until evidence exists)

Record pseudonymous reviewer ID, qualifications and independence statement,
commit, wheel hash, platform/runtime, review scope, method, finding severity,
reproducer, expected/actual result, remediation and retest. Keep unresolved
findings. A negative or inconclusive review is a legitimate outcome.

Promotion gate: full exact-head CI, artifact audit, no unresolved critical
mathematical or fail-open defects, reviewer findings dispositioned, and
separate explicit publication decision. This checklist is not a completed
review, a certification, or authorization to publish.

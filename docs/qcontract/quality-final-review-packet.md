# Internal final review packet — frozen and optimized profiles

Scope: existing #863–867, #841, #258. No new research scope, no release, no independent sign-off. Baseline main 0f8dd26c9fbfd3978e9b57b56b53a0b4cb444add, post-merge Alpha 47938009122 passed; #873 separately stages normalized artifact promotion and rollback. The recommended [frozen Alpha](current-profile.md) remains unchanged.

## Architecture decisions (candidate, not canonical promotion)

| Area | Source owner / decision | Evidence and remaining boundary |
|---|---|---|
| Typed programs and identity | packages/qcontract-core/src/qcontract/models.py | Keep immutable ProgramIR/Observable; specialize serialization only for exact typed ProgramIR, preserve subclass behavior and general JSON parser. No schema or digest change. |
| Claim creation | contracts.py owns Claim and private constructors; authoring_pilot.py retains public wrappers | Remove two function-local reverse imports, preserve factory ledger and signatures; 139→138 static edges, one lazy cycle→zero on installed unified core in #872. |
| Independent replay | portable_clifford.py local truth-table polynomials | Keep producer and checker logic separate. Change only sparse/dense mask transposition; do not combine independent algebra with wide_clifford.py producer. |
| Compact evidence | compact_evidence.py validates bounded shape, identity, canonical bytes and work | Keep fail-closed negative controls, no silent fallback; logical quotas are not process CPU/RSS/time bounds. |
| Optional native and interop | bridge.py, qiskit_adapter.py, reference_backend.py; explicit optional dependency boundaries | No mandatory core dependencies; explicit NumPy/vector, native and interoperability routes; do not infer universal native independent replay. |
| Research / Beta / hardware | research/qcontract_v0 and research/qpu_ibm; staged experimental Beta | Keep off default core import graph. No production claim from experimental interfaces; no physical job in this packet. |

#872 installed evidence: 39 modules, 132 non-function-local edges in both profiles, exact 12 root and 28 member signatures, 24 factory ledger cases and 5 invalid controls per OS, 685 passing preview tests and 5 skips in unified candidate. Exact frozen/optimized artifact recovery remains #873; architectural graph is static, not a proof about every dynamic path. Maintain [security boundary](sdk-evidence-provenance.md#trust-boundaries) and explicit compatibility version.

## Reproduce the quantitative tables offline

Obtain the five ZIPs named in [manifest](quality-science-reproduction-manifest.json) from their original GitHub Actions runs, using authorized access. Do not silently substitute a new run for an expired archive. Rename each to the manifest convention github-actions-artifact-ID.zip. No credentials, network, Qiskit or IBM account are needed for the offline checker itself.

Run `python research/qpu_ibm/quality_reviewer_packet.py /path/to/archives` from a checkout of this revision. The existing archive verifier validates all five SHA-256 digests, ten file entries and CRC; then original and fresh datasets are independently recomputed with the existing row checker. Three fresh payloads exactly match originals; timing report differs; summary counts match. The Bell routine recalculates even parity, correlation, Wilson 95% intervals and total variation from the four recorded count distributions; checks matched ISA/layout and shot denominators. A local diagnostic on the original artifacts independently verified all numerical rows (Python 3.13.5, pure archive/statistics computation, not runtime qualification).

| Recorded Bell arm | Basis | Even / shots | Correlation | Wilson 95% | TV to ideal |
|---|---|---:|---:|---|---:|
| Qiskit | Z | 113/128 | 0.765625 | [0.631268,0.855366] | 0.1171875 |
| QContract | Z | 125/128 | 0.953125 | [0.866713,0.983995] | 0.0234375 |
| Qiskit | X | 122/128 | 0.90625 | [0.803005,0.956684] | 0.078125 |
| QContract | X | 125/128 | 0.953125 | [0.866713,0.983995] | 0.0234375 |

One physical job, 512 shots, identical ISA/layout; differences are descriptive, not evidence of SDK-caused hardware advantage. Confidence intervals assume independent shots. Offline research rows do not increase physical sample size. Artifact hashes verify integrity relative to trusted expected digests, not authorship. #788 independent reviewer still required.

## Existing 23-issue closure routing

This is a disposition map, not a closure or new scope. All original acceptance criteria remain in effect. Group by primary next decision to avoid duplicate implementation.

| Group | Existing issue IDs | Next evidence |
|---|---|---|
| Local optimization / architecture / docs | #863 #864 #867 #841 #783 #784 | #873 artifact-level rollback, candidate recommendation decision, canonical docs and measured matched matrix; retain regression/losses. |
| Dedicated performance | #852 #844 #507 #100 | Authorized dedicated host, three sessions, comparable guarantees and RSS; shared runner not substitute. |
| Science and independent review | #865 #788 #840 #785 | Reviewer packet, held-out scope, mathematical review and signed-contract witness criteria. |
| Physical replication | #845 #821 | Rotate exposed credential, fresh quota, explicit bounded campaign approval; no new physical job. |
| Developer/agent study | #866 #462 #165 | Neutral reviewer-approved tasks, consent, five real developers/30 real agent runs. |
| Historical research | #510 #460 | Owner scope decision on effect-contract prototype and distinct application atlas; no expansion by default, no automatic closure. |
| Integration/governance | #258 #35 | Review 60 criteria without upgrading partial/external statuses by assertion; owner-approved deferrals where allowed and explicit release decision. |

## Review handoff

For exact candidate measurements and rollback requirements see #873; for scope and independent-review requirements see [scientific gates](scientific-review-gates.md) and [external execution gates](review-external-execution-gates.md). For root reference see [API inventory](quality-public-api.md) and [signatures](quality-api-signatures.md). The independent reviewer should rerun raw-statistics and original offline producer/oracle commands separately, reconstruct the admitted mathematical claims, inspect the changed source files and review negative cases. Actual review findings, participants and publication approval are not supplied by this packet.

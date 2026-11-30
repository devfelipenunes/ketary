# External pilot and RC stop gates

## Pilot protocol (candidate; reviewer approval required before collection)

Use the existing [external evaluation protocol](../qcontract-external-evaluation-protocol.md). Freeze the exact wheel hashes, task versions and rubric independently. Recruit five external developers; record consent, experience bands, task timing, correctness, assistance and failures. No fabricated or synthetic participant results.

| Task | Success condition |
|---|---|
| Install and Bell | Fresh supported environment; establish XX/ZZ from frozen intent without maintainer intervention |
| Phase mutant | Identify incorrect signed correlation despite unchanged computational-basis probabilities |
| Clean ancilla | Explain initialization assumption; distinguish data guarantee from clean workspace |
| Budget and unsupported | Correctly distinguish all four verdicts, do not accept unresolved required checks |
| CI evidence | Store report; make a required failing or unresolved claim fail CI |

Proposed first-use gate: at least 4/5 complete installation and first verification, median <=10 min; report denominators and every failure. This is formative, not proof of adoption or causal effectiveness. Independent reviewer may refine tasks before freezing. Agent study: ten matched task blocks, three arms (Qiskit tests, QContract neutral, QContract contract-first), equal tools/model/budget and randomized order, 30 actual trials. Separate synthetic harness tests from trials. No personal data in public results without consent.

## RC checklist

- [ ] R01–R10 acceptance evidence reviewed against 60 existing W criteria; explicitly resolve any P1 deferral with owner.
- [ ] Historical supersession review and canonical source migration; root product metadata matches actual distribution.
- [ ] Freeze one exact main commit; no new features after freeze.
- [ ] All required and substantive historical checks, exact-head installed matrix on three OS, negative controls, 25 application migration results reviewed.
- [ ] Core and optional runtime dependency reports, native notices, component inventory/SBOM scope, provenance, license review; no unresolved P0 findings.
- [ ] Verify artifact hashes, RECORD, ABI, package names, versions, wheel installation, documented rollback/yank procedure.
- [ ] Reproduce existing scientific evidence; no unqualified timing ranking; controlled host or explicit residual decision.
- [ ] External reviewer and pilot outcomes, or explicit owner-approved scope decision where allowed.
- [ ] Run local publication dry-run without upload; verify docs/version/CLI parity.
- [ ] Obtain explicit owner approval before public tag, registry upload or release announcement.

Current status: not an RC, not production-ready, not authorized for publication. CI on individual candidates does not satisfy the integrated gate.

## Product freeze: proposed Alpha versus research acceptance

Keep the existing 60 criteria and all current release gates unchanged until
an explicit owner decision. The local Alpha is not a claim of production
readiness. An experimental public distribution would still require exact
integrated CI, installed wheel and metadata evidence, reviewed mathematical
scope, fail-closed handling, documented resource/trust limits, dependency and
license/provenance review, public identity and separate publication approval.

The independent developer/agent studies and dedicated-host replication may
be considered for a separately recorded owner-approved deferral where the
existing roadmap permits it. They remain open and must not be reported as
completed. No general speed, usability, formal-certification or hardware
claims without the corresponding evidence. No new API, engine, algorithm or
namespace migration is required just to improve an issue count.

See [the comparative evidence](v0-comparative-evidence.md) and [the acceptance
ledger](v0-acceptance-ledger.md) for current scope and residual requirements.

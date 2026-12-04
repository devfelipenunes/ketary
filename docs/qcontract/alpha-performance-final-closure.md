# Alpha technical closure — F01–F08

Scope: #820, frozen runtime 006e87629329bcc8b3608a7445e5ffb230ca1e9e.
This follow-up changes docs and test harness only, preserving wheel bytes.
Exact new source head must pass the full matrix. No release authorization.

| Front | Status / gate |
| --- | --- |
| F01 | Internal review: strict magic/header length, exact canonical identity, bounded masks and trace, full independent replay, explicit verdict; trusted local pool, bounded pending/admission, ordered results, poison/drain after failure. No authentication, hostile sandbox, hard timeout or independent review claim. New 5064 checks locally passed with Python 3.13.5 (unsupported); reproduce in 3.12 matrix. |
| F02 | Shared runner paired lifecycle evidence approved in 47209906746; dedicated host remains outstanding. Use replicate_alpha_lifecycle.py with separately installed frozen and candidate wheels, record hardware/load/affinity; no new dedicated hardware claimed. |
| F03 | Clean offline venv, no dependencies, pip check, Bell PASS/FAIL, CLI and opt-in smoke test. 3.12 official fresh-install test pending CI; independent five-developer/30-agent trials not performed. |
| F04 | Core first-use guide with explicit historical native warning, executable example, scope and security limitations. |
| F05 | Single merge target #820. See disposition below; preserve branches and artifacts, no duplicate merge. |
| F06 | Await new exact-head gates and owner review. Branch protection not readable (403); do not bypass. |
| F07 | Run post-merge main qualification and verify wheel identity. Not performed before merge. |
| F08 | Reviewed core wheel and checksums already staged for internal use. Registry naming, notices/rights, signature, external gates or explicit owner-approved deferrals, and publication authorization remain outstanding. No tag/upload. |

## PR disposition

#808, #809, #814, #816, #817 and #819 are contained in #820; superseded for
integration, retain exact heads for evidence. Do not merge them separately.
#807 Lean and #810–#813/#815 are research evidence; #818 is reproducibility
evidence. Retain separate branches and do not merge them into the core
candidate. Close superseded PRs only after the single integration is
approved, or explicit owner direction; no branch deletion or history rewrite.

## Remaining release gates

The existing local release identity and 60-item acceptance ledger continue
to govern release decisions. This technical review is not independent review,
does not complete external human/agent trials and does not waive controlled-host
replication. A release requires explicit approval and resolution or documented
owner-approved deferral of applicable gates. Do not represent the candidate
as production-ready or publicly distributed.

# Product release gates — frozen functionality

## R10: retirement coverage
Twelve archived workflow blobs were manually fetched and matched to the
retirement manifest: alpha-clean-rebuild, alpha-optional-notices,
alpha-third-closure, hardware-matrix, full-platform-qualification,
native-abi, mutation-audit, production-mutations, namespace compatibility,
namespace rehearsal, validate, native-engine-audit.
The old root SDK, dynamic suite, QuEST/hardware probes and historical
namespace compatibility are not current product scope. Do not import them
or count their coverage in the current SDK.

Potentially relevant obligations still requiring semantic review:
clean wheel rebuild and notices (W02.04/W12.02); sanitizer/ABI scope
(W02.02/W12.02); mathematical mutants and malformed-input coverage
(W06.05); scoped installed typing and coverage (W01.05/W04.05);
performance comparability and controlled host (W10.01/W10.04).
Existing Alpha matrix, notice inventory and native-source checks are
candidate evidence, not automatic replacements. The new audit script
checks all 93 archived blob identities and identifies exact command
overlap with 22 current workflows; no semantic-equivalence conclusion
or protected-check approval follows from a textual match.

## R11: prioritize residual acceptance
The 60-row crosswalk remains 14 verified, 39 partial, 2 pending,
5 external. Close W01.04/W02.04/W02.05/W04.05/W09.03/W12.02 first
with installed API, parity, wheel ownership and metadata. Do not waive
W06.05, W10.04, W11 or remaining P0 requirements. Final public identity,
required-check settings and independent sign-off remain open.

## R12–R13: proposed public surface and artifacts
The staged candidate adds explicit __all__ from the existing twelve core
exports; it does not alias native types. Compare signatures, four producer
verdicts, replay outcomes, report hashes and tampered report rejection
against the baseline. Preserve only exact tested wheel bytes in the
separate P02 candidate bundle, with manifest hashes and commit.
This is a local CI artifact, not an install recommendation, public name
reservation, PyPI release, approved compatibility promise or main merge.

## R14–R20 correction checkpoint

The original #660 head 27706ee passed all three OS runtime, API signature
and report parity jobs, but failed the repository audit (set/dict
intersection) and final matrix (artifact common-root shift). Fix the
intersection and preserve the original Alpha artifact path contract.
Publish only private CI artifacts in a separate candidate matrix; verify
their exact commit, metadata, RECORD, hashes, evidence and lifecycle.
Two fresh staging/build roots for each pure wheel must yield byte-equal
canonical wheels; compare pure hashes across the three OS separately.
No claim of native binary reproducibility.

Expand report mutation and replay exhaustion controls on both installed
baselines. Do not change the mathematical producer, checker, or verdict
rules to satisfy a packaging test. R18 remains partial until acceptance
clauses and retirement semantics are reviewed; R19 is local documentation,
not stable public API approval; R20 is a local rehearsal, not RC sign-off.
The original #657 and #659 heads are unchanged. Keep all 60 classifications
until evidence satisfies their full scoped acceptance.

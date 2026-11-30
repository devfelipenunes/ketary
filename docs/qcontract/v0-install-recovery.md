# Local Alpha installation, dry-run and recovery procedure

Scope: trusted local wheels only. No registry upload or release authorization.

## Install and recover

1. Keep the exact previous qualified artifact ZIP, its commit, wheel hashes and constraints file in a trusted location. Verify the artifact matrix before selecting the wheel bundle for your OS and Python 3.12.
2. Create a separate virtual environment for every candidate. Do not replace files inside an existing working environment. Use the same isolated bundle installer and the matching constraints file. The dependency index is still required unless independently mirrored.
3. Run pip check, confirm the three distribution versions, and run the existing installed qualification and first-contract examples. Retain results and exact commit.
4. If any gate fails, stop using the candidate environment. Switch your application back to the previous qualified environment. Do not attempt an in-place downgrade; the previous wheel and environment must remain intact.
5. If the prior environment no longer exists, recreate it from its trusted previous bundle and constraints, then rerun the same checks before switching.

A rollback here means selecting a previously qualified local environment, not
undoing data migration or claiming cross-version compatibility. The final
namespace/version policy remains a release gate.

## Publication dry-run (no upload)

Use the integrated Alpha workflow with the exact frozen main commit. Verify the
matrix evidence, dependency and license reports, wheel metadata and RECORD,
installed public interface, compatibility, supported OS/ABI, documentation,
and unresolved criteria. Record a signed-off checklist and proposed tag
without creating the tag, pushing a release or invoking a package upload.
A public registry yank procedure depends on the final approved package and
registry; it is not equivalent to rollback and cannot remove existing installs.

## Remaining acceptance

A real clean-environment reinstall of a previous qualified version and switch
back test are still required for final acceptance. No public release, tag, or
registry operation is authorized by this procedure.

# Canonical source ownership — draft integration

Approved checkpoint #662, commit 68760ecd877a46cac534b45e24b29e2193f554c3:
4/4 Alpha jobs passed, both normalized Python wheels matched the direct
source rehearsal on each of three OS. Preserve its exact artifacts.
The previous grep inventory found 38 old core-module references, 8 old
distribution references, 10 CLI references, 14 old native distribution
references, 42 from-import and 29 import matches; overlap is possible.

This branch moves the actual 28 core modules plus entrypoint and marker
into packages/qcontract-core/src/qcontract; it does not install the old
namespace. Metadata and native extraction output ownership are aligned
with the proposed private backend. The next-session native discovery
is additionally corrected: the public core cannot establish native
availability by finding itself. The existing session acceptance script
must exercise missing native with explicit opt-in and the existing
canonical core job now runs that script, alongside checked lifecycle,
docs and downstream tests. Selected typed-domain/bridge consumers
and first-use examples are migrated by explicit import semantics.

The native runtime still uses an extraction recipe for 32 modules.
This branch is deliberately an incomplete integration draft: remaining
native tests, application scripts, release metadata, artifact auditing,
comparative and research workflows and the former rehearsal scripts
still require conversion. Do not disable failing checks, merge or
publish. No old public alias, new SDK feature, public name reservation
or change to mathematical contracts. Do not count previous passing
workflows as exact-head qualification of this source move.

Acceptance remains 14 verified, 39 partial, 2 pending, 5 external.
Next: run canonical-core and source ownership, migrate remaining
native and comparative consumers, replace experimental release gates
with direct canonical builds, then exact-head integrated qualification.

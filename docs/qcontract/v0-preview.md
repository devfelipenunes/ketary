# Local QContract V0 preview (experimental)

This is a local preview, not a public release. The default profile remains
independent of the native Alpha distribution; explicit native verification
is available when the qualified local Alpha and Rust wheels are installed.
The isolated wheel is for CPython 3.12 on the three CI platforms. It has no
declared runtime dependencies. Its **verification** profile is static ideal
Clifford H/S/Sdg/X/Z/CX, Transition and StateEigen, up to 1024 wires with
bounded logical work. Numerical reference execution has separate resource
caps and admits Clifford+T; checked execution currently requires Clifford
claims to PASS. No physical guarantee, general 1024-qubit simulation,
dynamic measurement or arbitrary angle support. No Lean runtime dependency.

## Install locally

For the reviewed Alpha wheel, follow [the canonical current profile](current-profile.md). The following source-build path is a developer rehearsal, not a substitute for the audited wheel.

From the repository root, with Python 3.12:
```sh
python -m pip wheel --no-deps --wheel-dir preview-wheel ./packages/qcontract-core
```
In a fresh virtual environment, install the exact generated wheel by path
using `python -m pip install --no-index --no-deps path/to/wheel.whl`. Do not install
an unverified package of the same name from a public index. Wheel artifacts
and qualification reports are attached to the preview CI.

## Bell / GHZ workflow

```python
from qcontract import (
    Circuit, Observable, ContractIR, state_eigen,
    verify, compile_checked, run_checked,
)

n = 16
intent = ContractIR(n, (
    state_eigen("global X", observable=Observable(n, (1 << n)-1, 0)),
    state_eigen("end Z correlation", observable=Observable(n, 0, 1 | (1 << (n-1)))),
))
program = Circuit(n).h(0)
for i in range(1, n):
    program.cx(0, i)
program = program.snapshot()
assert all(row.status == "PASS" for row in verify(program, intent))
artifact = compile_checked(program, intent)
result = run_checked(artifact, intent)
print(result.sample(128, seed=7))
```

Keep the intended contract in an independently reviewed file. Do not
derive requirements from the implementation under test. PASS and FAIL
are mathematical determinations under admitted ideal semantics;
INCONCLUSIVE is not a failure proof and UNSUPPORTED is outside scope.
Checked compilation requires source and final PASS and valid rewrite
replay. Checked run binds the final program and intent, replays the
rewrite and re-verifies the final artifact. Numerical outputs remain
numerical results. Work quota is not wall time or physical memory.

## CLI

```sh
qcontract describe
qcontract init bell
qcontract check bell/program.json bell/contract.json
qcontract verify bell/program.json bell/contract.json
qcontract explain bell/program.json bell/contract.json
qcontract export bell/program.json bell/contract.json
qcontract run bell/program.json bell/contract.json --shots 128 --seed 7
```

The CLI reads bounded declarative JSON and emits versioned JSON reports
(except export, which emits ProgramIR v1). Exit 0 means success, 1 means
verification did not establish all requirements, and 2 means invalid
input or operation error. Do not treat arbitrary Python as sandboxed.
`describe/check/verify/explain` are read-only and usable by agents.
No independent agent or human evaluation has been completed.

## Interoperability

The optional adapter accepts trusted canonical static Qiskit circuits
with eight gate types and zero global phase. It rejects classical
registers, resets, arbitrary custom gates and symbolic parameters.
OpenQASM3 export uses the optional Qiskit library. Import delegates to
its optional parser. The interop pilot checks 36 structural round-trips
and six rejected out-of-scope sources. Only trusted static canonical
sources are admitted; this is not a sandbox or a general QASM importer.
The installed preview does not require or install Qiskit itself.
Finite phase helpers express integer multiples of pi/4 as exact gates;
controlled phase admits only even multiples. They are not general RZ
or arbitrary-angle QFT. The core-only verifier rejects non-Clifford
programs, even if the numerical backend can execute them.

## Local native bundle installation

Use the artifact from the reviewed Alpha qualification for your OS and
Python 3.12. Extract its `bundle/` folder containing the three wheels
and manifest.json. Use the installer and constraints file from the same
reviewed source revision in a fresh virtual environment:

```sh
python -m pip install --only-binary=:all: --no-deps pip==26.3
python -I research/qcontract_v0/install_bundle.py path/to/bundle --constraints constraints/linux-py312.txt
```

The first command pins the installer used by the qualified core dependency audit. It is a separate bootstrap step; the second command installs the local three-wheel bundle in one pip invocation. The audit applies to the exact reviewed versions and does not establish future security or cover optional extras.

The helper validates the declared wheel names, hashes and complete local
wheel set before one constrained pip invocation, then runs pip check.
The manifest must come from a trusted source; it is not a signature.
External dependencies still resolve from the configured package index.
This is neither an offline installer nor a public distribution. See the
[developer reference](v0-developer-reference.md) for project CI usage.

## Optional exact native profile

Install the qualified local native and Alpha wheels from the same
qualification artifact (and their declared dependencies), not packages
of similar names from a public index. Qiskit is an optional Alpha extra.
The native route is deliberately explicit:

```python
rows = verify(program, intent, engine="native", references={})
```

The native route supports ten typed domains within their existing limits
(up to 64 wires, with narrower domain-specific bounds). Reference-based
claims require an explicit digest-to-ProgramIR dictionary. The default
wide-clifford route remains unchanged; no automatic dependency installation.
Checked compilation, execution and the CLI still use the core-only
Clifford profile. The optional native route is a verification interface,
not a general native execution backend. The combined candidate must pass
its own installed qualification.

## Portable reports

```python
from qcontract.portable_report import make_report, check_report
raw = make_report(program, intent)
checked = check_report(program, intent, raw)
assert checked.status == "valid"
assert all(row.verdict == "PASS" for row in checked.rows)
```

This report format is scoped to the independent Clifford profile.
A partial report has missing or exhausted evidence; a valid report
can contain verified FAIL verdicts. A digest is not a signature. Logical
budgets and claimed timing are not independently proven resource usage.

## Testing and limitations

Preview CI exercises installation, Bell/GHZ at 2/16/1024 wires, rewrite
and intent tamper controls, CLI and unsupported gates. Separate Alpha
CI checks adapter controls and the existing native candidate. There are
still independent migration, performance, security, external reviewer,
and public release gates. This is a local qualification artifact only.

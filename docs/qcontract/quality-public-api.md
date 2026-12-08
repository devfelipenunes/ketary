# Local Alpha — supported public export and CLI inventory

Use the [canonical installed profile](current-profile.md). Experimental local 0.1.0a0 and 0.1.0a0+quality.unified.1, Python 3.12, no stable public registry or ABI promise. The root exports below are the explicit `qcontract.__all__` surface. The reference describes additional methods and opt-in modules in [developer reference](v0-developer-reference.md); not every experimental module is a supported root export.

| Root symbol | Purpose and constraints |
|---|---|
| `ProgramIR` | Immutable typed program; width and operations validated; canonical identity and explicit composition. |
| `Observable` | Signed Hermitian Pauli with explicit width; rightmost label is wire zero. |
| `ContractIR` | Immutable ordered named obligations, widths match program, 1–64 claims. |
| `Circuit` | Mutable authoring builder; snapshot before verification. |
| `transition` | All-input signed Pauli conjugation property. |
| `state_eigen` | Zero-input ideal state eigencondition. |
| `resources` | Logical circuit counts, not physical resource guarantees. |
| `ResourceLimits` | Logical limits; no hard CPU/RSS promise. |
| `ExecutionPolicy` | Explicit bounded numerical execution backend and limits. |
| `verify` | Admitted mathematical decisions; PASS, FAIL, UNSUPPORTED, INCONCLUSIVE. |
| `compile_checked` | Checked Clifford source and rewrite lifecycle; rechecks obligations. |
| `run_checked` | Checked numerical execution, not a physical proof or a reusable report authority. |

| CLI command | Purpose |
|---|---|
| `describe` | Installed capabilities and scope |
| `init` | Create local teaching input files |
| `check` | Validate typed inputs |
| `verify` | Evaluate required mathematical obligations |
| `explain` | Report diagnostics |
| `export` | Export admitted program data |
| `run` | Checked numerical execution |

CLI exit 0 success, 1 requirements not established, 2 invalid input/operation. See [onboarding](v0-alpha-onboarding.md), [first use](alpha-performance-first-use.md), [trust boundaries](sdk-evidence-provenance.md) and [security](../../SECURITY.md). Optional bound workflow, native, experimental Beta and QPU research are separate from the supported root list. No arbitrary-angle, dynamic measurement or hostile-code sandbox claim.

The installed inventory gate emits actual Python signatures for all 12 exports; signatures are evidence of the installed candidate, not a new API compatibility promise. Coverage of export names is not complete coverage of all class methods or human reader experience.

## Public class members

The following inventory covers public methods and properties declared by the six exported classes, excluding dataclass fields and Python special methods. Constructors and fields remain part of the root-symbol reference; exact callable signatures are captured from the installed wheel in the architecture/docs evidence.

| Member | Usage and failure boundary |
|---|---|
| `ProgramIR.to_data` | Return typed program data. |
| `ProgramIR.to_json` | Encode canonical program bytes. |
| `ProgramIR.digest` | SHA-256 identity of canonical program, not authenticity. |
| `ProgramIR.from_json` | Decode bounded typed bytes; malformed inputs rejected. |
| `ProgramIR.then` | Sequential same-width composition; width mismatch rejected. |
| `ProgramIR.adjoint` | Reverse order and invert admitted gates. |
| `Observable.from_label` | Parse signed Pauli labels, rightmost wire zero; invalid labels rejected. |
| `Observable.mask_for` | Retrieve signed masks for matching width; mismatch rejected. |
| `ContractIR.states` | Named +1 zero-input eigenconditions; typed labels, 1–64 claims. |
| `ContractIR.transitions` | Named (before, after) tuples; malformed pairs rejected. |
| `ContractIR.to_data` | Return ordered typed claim data. |
| `ContractIR.to_json` | Canonical contract bytes. |
| `ContractIR.digest` | Binds ordered named obligations; not publisher authentication. |
| `ContractIR.from_json` | Decode bounded typed contract; malformed data rejected. |
| `Circuit.width` | Read-only declared wire count. |
| `Circuit.append` | Append one admitted gate with explicit wires; invalid gate, arity, wire or capacity rejected. |
| `Circuit.h` | Append Hadamard. |
| `Circuit.s` | Append S. |
| `Circuit.sdg` | Append inverse S. |
| `Circuit.x` | Append Pauli X. |
| `Circuit.z` | Append Pauli Z. |
| `Circuit.t` | Append T; default Clifford verification may be unsupported. |
| `Circuit.tdg` | Append inverse T. |
| `Circuit.cx` | Append controlled X; distinct valid wires required. |
| `Circuit.snapshot` | Immutable independent program snapshot. |
| `Circuit.from_program` | Mutable independent builder initialized from typed program. |
| `Circuit.extend` | Append typed program with identity or explicit injective wire mapping; atomic validation. |
| `ResourceLimits.violations` | Return violated logical limit names; not a process memory/time supervisor. |

ExecutionPolicy has no additional declared public methods. Its constructor selects the numerical backend and work/support limits; see [developer reference](v0-developer-reference.md). Constructors and methods do not grant a physical correctness guarantee. The optional bound workflow is distinct from the root export surface.

## From first contract to failure diagnosis

```python
from qcontract import Circuit, ContractIR, verify
from qcontract.sdk_workflow import bind, SDKPolicy

intent = ContractIR.states(2, xx="XX", zz="ZZ")
p = Circuit(2).h(0).cx(0, 1).snapshot()
flow = bind(intent)
report = flow.verify(p).require(portable=True)
assert flow.replay(p, report.evidence).established

mutant = Circuit.from_program(p).z(0).snapshot()
assert [r.status for r in verify(mutant, intent)] == ["FAIL", "PASS"]
assert not flow.replay(mutant, report.evidence).established

unsupported = Circuit(1).t(0).h(0).t(0).snapshot()
assert verify(unsupported, ContractIR.states(1, z="Z"))[0].status == "UNSUPPORTED"
limited = bind(intent, policy=SDKPolicy(max_work=1)).verify(p)
assert not limited.accepted
assert any(row.verdict == "INCONCLUSIVE" for row in limited.rows)
```

FAIL refutes a stated obligation; UNSUPPORTED and INCONCLUSIVE do not establish one. Preserve the required program/contract identities and never execute solely because a report was supplied. For setup and recovery see [current profile](current-profile.md#troubleshooting).

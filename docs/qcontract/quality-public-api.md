# Frozen local Alpha — supported public export and CLI inventory

Use the [canonical installed profile](current-profile.md). Experimental local 0.1.0a0, Python 3.12, no stable public registry or ABI promise. The root exports below are the explicit `qcontract.__all__` surface. The reference describes additional methods and opt-in modules in [developer reference](v0-developer-reference.md); not every experimental module is a supported root export.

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

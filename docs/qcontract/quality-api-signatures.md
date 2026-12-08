# Installed core API signatures — frozen and optimized local Alpha

Canonical [public root inventory](quality-public-api.md) and [developer reference](v0-developer-reference.md). Exact signatures from installed qualification artifact 16100595346 (run 47909604335), 12 root exports and 28 declared class methods/properties. This is not a stable API promise. Names, annotations and defaults below reflect Python 3.12 inspection rather than new overloads. The optimized local wheel preserves all signatures exactly, as checked in #872 and #875. Optional experimental modules have separate contracts.

## Signature ledger

```text
ProgramIR: (width: int, operations: tuple[qcontract.models.Operation, ...] = ()) -> None
Observable: (width: int, x: int, z: int, sign: int = 0) -> None
ContractIR: (width: int, claims: tuple[qcontract.contracts.Claim | qcontract.domains.NamedDomain, ...]) -> None
Circuit: (width: int)
transition: (name: str, *, before: qcontract.models.Observable | str, after: qcontract.models.Observable | str) -> qcontract.contracts.Claim
state_eigen: (name: str, *, observable: qcontract.models.Observable | str) -> qcontract.contracts.Claim
resources: (program: qcontract.models.ProgramIR) -> qcontract.authoring_pilot.LogicalResources
ResourceLimits: (max_width: int | None = None, max_gates: int | None = None, max_t_count: int | None = None, max_two_qubit_gates: int | None = None, max_depth: int | None = None) -> None
ExecutionPolicy: (backend: str = 'sparse', max_work: int = 4000000, max_support: int = 65536) -> None
verify: (program, plan, *, max_work=2000000, engine='wide-clifford', references=None)
compile_checked: (program, plan, *, max_work=2000000)
run_checked: (artifact, plan, *, backend='sparse', max_work=2000000, execution_policy=None, report_usage=False)
ProgramIR.to_data: (self)
ProgramIR.to_json: (self)
ProgramIR.digest: property
ProgramIR.from_json: (raw)
ProgramIR.then: (self, other)
ProgramIR.adjoint: (self)
Observable.from_label: (label)
Observable.mask_for: (self, width)
ContractIR.states: (width: int, /, **properties: qcontract.models.Observable | str) -> 'ContractIR'
ContractIR.transitions: (width: int, /, **properties: tuple[qcontract.models.Observable | str, qcontract.models.Observable | str]) -> 'ContractIR'
ContractIR.to_data: (self)
ContractIR.to_json: (self)
ContractIR.digest: property
ContractIR.from_json: (raw)
Circuit.width: property
Circuit.append: (self, gate: str, *wires: int) -> 'Circuit'
Circuit.h: (self, w: int) -> 'Circuit'
Circuit.s: (self, w: int) -> 'Circuit'
Circuit.sdg: (self, w: int) -> 'Circuit'
Circuit.x: (self, w: int) -> 'Circuit'
Circuit.z: (self, w: int) -> 'Circuit'
Circuit.t: (self, w: int) -> 'Circuit'
Circuit.tdg: (self, w: int) -> 'Circuit'
Circuit.cx: (self, control: int, target: int) -> 'Circuit'
Circuit.snapshot: (self) -> qcontract.models.ProgramIR
Circuit.from_program: (program: qcontract.models.ProgramIR) -> 'Circuit'
Circuit.extend: (self, program: qcontract.models.ProgramIR, *, wires: tuple[int, ...] | None = None) -> 'Circuit'
ResourceLimits.violations: (self, program: qcontract.models.ProgramIR) -> tuple[str, ...]
```

The first 12 entries describe constructors and root functions. A `property` is accessed without parentheses. Dataclass constructor fields appear in their constructor signatures. See [supported profiles](current-profile.md) before using optional native, interoperability or experimental interfaces. Verification status and numerical execution are distinct. For error handling and recovery, use [first use](alpha-performance-first-use.md) and [onboarding](v0-alpha-onboarding.md).

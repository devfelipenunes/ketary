"""Installed-wheel direct bridge qualification; block Qiskit on core path."""
import importlib.abc
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from qcontract.models import Operation, ProgramIR, Observable
from qcontract.contracts import Claim, ContractIR
from qcontract.bridge import pack, prepare_program, verify_program


class BlockQiskit(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "qiskit" or fullname.startswith("qiskit."):
            raise ImportError("Qiskit not permitted on independent path")


def main():
    assert sys.flags.isolated
    block = BlockQiskit()
    sys.meta_path.insert(0, block)
    import _qcontract_native_api as qcontract
    assert pathlib.Path(qcontract.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve())
    spec = ContractIR(2, (
        Claim("map Z", "transition", Observable.from_label("XX"), Observable.from_label("IZ")),
        Claim("X correlation", "state-eigen", Observable.from_label("XX")),
        Claim("Z correlation", "state-eigen", Observable.from_label("ZZ")),
    ))
    bell = ProgramIR(2, (Operation("h",(0,)), Operation("cx",(0,1))))
    phase = bell.then(ProgramIR(2,(Operation("z",(0,)),)))
    cases = ((bell, ("PASS","PASS","PASS")), (phase, ("FAIL","FAIL","PASS")))
    rows = []
    for program, want in cases:
        result = verify_program(program, spec)
        statuses = tuple(r.status for _,r in result.results)
        assert statuses == want, (statuses, want)
        assert all(r.status == "INCONCLUSIVE" for _,r in verify_program(program,spec,max_work=1).results)
        rows.append({"program":program.digest,"contract":spec.digest,"status":statuses})
    assert not any(k == "qiskit" or k.startswith("qiskit.") for k in sys.modules)
    sys.meta_path.remove(block)
    # Compare exact lowering and full reports through legacy adapter separately.
    from qiskit import QuantumCircuit
    from _qcontract_native_api import Named, Plan, Transition, StateEigen
    plan = Plan(tuple(Named(c.name, Transition(*c.legacy_masks(2)) if c.domain=="transition"
                            else StateEigen(c.after.mask_for(2))) for c in spec.claims))
    all_gates = ProgramIR(2, tuple(Operation(g,(0,1) if g=="cx" else (0,)) for g in ("h","s","sdg","x","z","cx","t","tdg")))
    for program in (bell,phase,all_gates,bell.adjoint(),ProgramIR(2)):
        qc = QuantumCircuit(program.width)
        for op in program.operations:
            getattr(qc, op.gate)(*op.wires)
        old = qcontract.prepare(qc)
        new = prepare_program(program)
        assert old.snapshot_id == new.snapshot_id
        for budget in (1,1000,2_000_000):
            assert plan.verify(old,max_work=budget) == plan.verify(new,max_work=budget)
    print(json.dumps({"scope":"direct packed bridge, blocked Qiskit imports, legacy parity for five programs",
                      "rows":rows,"parity_batches":15,"packed_bell":pack(bell).hex()},indent=2))


if __name__=="__main__":
    main()

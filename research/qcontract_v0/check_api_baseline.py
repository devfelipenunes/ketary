"""Installed local Alpha compatibility control; no Qiskit dependency."""
import importlib.metadata as md
import importlib.util
import inspect
import json
from pathlib import Path
import _qcontract_native_api as qcontract
import qcontract as core

def check():
    baseline=json.loads((Path(__file__).resolve().parents[2]/"docs/qcontract/v0-api-baseline.json").read_text(encoding="utf-8"))
    assert baseline["schema"]=="qcontract.alpha-api-baseline/v1"
    for key,module in (("core",core),("native",qcontract)):
        spec=baseline[key]
        assert md.version(spec["distribution"])==spec["version"]
        assert all(hasattr(module,n) for n in spec["exports"])
        assert len(spec["exports"])==len(set(spec["exports"]))
    assert list(core.__all__)==baseline["core"]["exports"]
    assert not any(hasattr(core,n) for n in ("Pauli","Plan","Prepared","_prepare_packed"))
    assert importlib.util.find_spec("qcontract_v0_preview") is None
    assert Path(core.__file__).resolve().is_relative_to(Path(__import__("sys").prefix).resolve())
    assert Path(qcontract.__file__).resolve().is_relative_to(Path(__import__("sys").prefix).resolve())
    assert core.transition is not qcontract.transition
    assert core.ContractIR is not qcontract.Contract
    names={}
    exec("from qcontract import *",names)
    assert set(names)-{"__builtins__"}==set(core.__all__)
    assert set(qcontract.__all__)==set(baseline["native"]["exports"])
    assert qcontract.__version__==baseline["native"]["version"]
    assert md.version(baseline["native_extension"]["distribution"])==baseline["native_extension"]["version"]
    assert importlib.util.find_spec("qiskit") is None
    assert importlib.util.find_spec("ketary") is None
    assert "_prepare_packed" not in qcontract.__all__
    # These functions have distinct semantics; do not alias them during migration.
    assert tuple(inspect.signature(core.state_eigen).parameters)==("name","observable")
    assert tuple(inspect.signature(qcontract.zero_input).parameters)==("name","stabilizes")
    assert tuple(inspect.signature(core.verify).parameters)==("program","plan","max_work","engine","references")
    assert tuple(inspect.signature(qcontract.Plan.verify).parameters)==("self","engine","max_work")
    return {"core_exports":len(baseline["core"]["exports"]),"native_exports":len(baseline["native"]["exports"]),
            "scope":"local compatibility baseline, not stable public API"}

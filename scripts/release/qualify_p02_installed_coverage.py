"""Qualify the installed relocated SDK without changing existing predicates."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile

from rehearse_unified_namespace import ROOT, OLD, NATIVE, run


def core_controls(exe, baseline):
    with tempfile.TemporaryDirectory(prefix="qcontract-installed-controls-") as tmp:
        root=Path(tmp)
        results={}
        for name in ("qualify_preview.py","qualify_first_use.py"):
            original=ROOT/"research/qcontract_v0"/name
            source=original.read_text(encoding="utf-8")
            source=source.replace('find_spec("qcontract")','find_spec("'+NATIVE+'")')
            source=source.replace(OLD,"qcontract").replace("qcontract-preview","qcontract")
            dest=root/name
            dest.write_bytes(source.encode("utf-8"))
            old=json.loads(run(baseline,"-I",original,capture_output=True,text=True).stdout)
            new=json.loads(run(exe,"-I",dest,capture_output=True,text=True).stdout)
            if name=="qualify_first_use.py":
                old.pop("elapsed_seconds")
                new.pop("elapsed_seconds")
            assert old==new,(name,old,new)
            results[name]=new
        doc=ROOT/"docs/qcontract/p02-migration-rehearsal.md"
        blocks=doc.read_text(encoding="utf-8").split("```python\n")[1:]
        assert blocks
        for block in blocks:
            run(exe,"-I","-c",block.split("```",1)[0])
        results["proposed_document_blocks"]=len(blocks)
        return results


FFI = """
import importlib.util, json
import qcontract_native_alpha as n
assert importlib.util.find_spec("qiskit") is None
assert n.SCHEMA_VERSION==1
p=n.PackedCircuit(2,bytes((0,0,0,5,0,1)))
assert p.width==2 and p.gate_count==2
# Both identity and a Bell stabilizer have known independent outcomes.
i=(0,0,0)
assert p.transition(i,i,16,100)[0] is True
assert p.transition((0,1,0),(3,0,0),16,100)[0] is True
assert p.transition((0,1,1),(3,0,0),16,100)[0] is False
bad=[lambda:n.PackedCircuit(True,b""),lambda:n.PackedCircuit(0,b""),
     lambda:n.PackedCircuit(65,b""),lambda:n.PackedCircuit(2,b"\\x00"),
     lambda:n.PackedCircuit(2,bytes((8,0,0))),
     lambda:n.PackedCircuit(2,bytes((0,2,0))),
     lambda:n.PackedCircuit(2,bytes((5,1,1))),
     lambda:n.PackedCircuit(2,bytes((0,0,1))),
     lambda:p.transition((True,0,0),i,16,100),
     lambda:p.transition([0,0,0],i,16,100),
     lambda:p.transition((4,0,0),i,16,100),
     lambda:p.transition((0,0,2),i,16,100),
     lambda:p.transition(i,i,0,100),
     lambda:p.transition(i,i,4097,100),
     lambda:p.transition(i,i,16,0),
     lambda:p.transition(i,i,16,2000001)]
for call in bad:
    try:call()
    except (TypeError,ValueError,OverflowError):pass
    else:raise AssertionError("invalid FFI admission")
try:p.transition(i,i,16,1)
except n.BudgetExceeded:pass
else:raise AssertionError("budget limit not enforced")
print(json.dumps({"positive":3,"invalid":len(bad),"budget_rejection":1,
                  "schema":n.SCHEMA_VERSION,"qiskit_installed":False}))
"""


def ffi_controls(exe):
    return json.loads(run(exe,"-I","-c",FFI,capture_output=True,text=True).stdout)

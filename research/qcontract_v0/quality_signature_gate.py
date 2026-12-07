"""Compare the documented signature ledger to the actual installed wheel."""
import inspect,json
from pathlib import Path
import qcontract as qc
ROOT=Path(__file__).resolve().parents[2]
def main():
    ref=(ROOT/"docs/qcontract/quality-api-signatures.md").read_text(encoding="utf-8")
    block=ref.split("```text\n",1)[1].split("```",1)[0]
    documented=dict(line.split(": ",1) for line in block.splitlines() if line)
    actual={}
    for name in qc.__all__:
        x=getattr(qc,name);actual[name]=str(inspect.signature(x))
        if inspect.isclass(x):
            for k,v in vars(x).items():
                if k.startswith("_"):continue
                if isinstance(v,property):s="property"
                elif isinstance(v,(classmethod,staticmethod)):s=str(inspect.signature(getattr(x,k)))
                elif inspect.isfunction(v):s=str(inspect.signature(v))
                else:continue
                actual[f"{name}.{k}"]=s
    assert actual==documented,{"missing":sorted(set(actual)-set(documented)),"extra":sorted(set(documented)-set(actual)),
        "mismatched":{k:[documented[k],v] for k,v in actual.items() if k in documented and documented[k]!=v}}
    print(json.dumps({"root_exports":len(qc.__all__),"members":len(actual)-len(qc.__all__),"signature_parity":"PASS"}))
if __name__=="__main__":main()

"""Installed Python distribution inventory before optional Qiskit extras."""
from importlib import metadata
import json,sys,platform
def main():
    rows=[]
    for d in metadata.distributions():
        m=d.metadata
        name=m["Name"]
        if not name:raise ValueError("unnamed distribution")
        rows.append({"name":name,"version":d.version,"requires":list(d.requires or ()),
                     "license_expression":m.get("License-Expression"),"license":m.get("License"),
                     "license_files":m.get_all("License-File",[])})
    rows.sort(key=lambda x:x["name"].lower())
    print(json.dumps({"schema":"qcontract.python-components/v1","python":sys.version,
                      "platform":platform.platform(),"components":rows,
                      "scope":"installed Python metadata only; not complete Rust/transitive SBOM or license clearance"},indent=2))
if __name__=="__main__":main()

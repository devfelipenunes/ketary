"""Read-only local packaging rehearsal, not a release authorization.

Reuse the exact-commit artifact auditor. Check wheel METADATA against the
current local identity baseline; no package installation, tag or upload.
"""
import argparse
from email.parser import BytesParser
import io
import json
from pathlib import Path
import runpy
import zipfile
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet

ROOT=Path(__file__).resolve().parents[2]
AUDIT=runpy.run_path(str(ROOT/"scripts/release/audit_alpha_matrix.py"))

def require(ok,message):
    if not ok:raise ValueError(message)

def reqset(values):
    return {str(Requirement(v)) for v in values}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit",required=True)
    parser.add_argument("--archive-kind",choices=("provided-zip","repacked-directory"),default="provided-zip")
    parser.add_argument("artifacts",nargs=3,type=Path)
    args=parser.parse_args()
    matrix=AUDIT["audit"](args.artifacts,args.commit)
    matrix["archive_digest_scope"]=args.archive_kind
    require(matrix["status"]=="passed","matrix gate")
    baseline=json.loads((ROOT/"docs/qcontract/v0-api-baseline.json").read_text(encoding="utf-8"))
    expected={baseline[k]["distribution"]:baseline[k]["version"] for k in ("core","native","native_extension")}
    core=baseline["core"]["distribution"]
    native=baseline["native"]["distribution"]
    extension=baseline["native_extension"]["distribution"]
    dependencies={
        core:reqset(['qiskit==2.6.2; extra == "interop"','qiskit-qasm3-import==0.6.0; extra == "interop"']),
        native:reqset(['numpy>=1.26,<3','qcontract-native-alpha-local==0.1.0','qiskit==2.6.2; extra == "qiskit"']),
        extension:set(),
    }
    output=[]
    for archive in args.artifacts:
        with zipfile.ZipFile(archive) as z:
            manifest=json.loads(z.read("bundle/manifest.json"))
            seen=set()
            for row in manifest["wheels"]:
                with zipfile.ZipFile(io.BytesIO(z.read("bundle/"+row["file"]))) as w:
                    files=[x for x in w.namelist() if x.endswith(".dist-info/METADATA")]
                    require(len(files)==1,"metadata count")
                    m=BytesParser().parsebytes(w.read(files[0]))
                    name=m["Name"]
                    require(name in expected and name not in seen and m["Version"]==expected[name],"identity")
                    require(SpecifierSet(m["Requires-Python"])==SpecifierSet(">=3.12,<3.13"),"Python range")
                    require(m["License-Expression"]=="Apache-2.0","license declaration")
                    require(reqset(m.get_all("Requires-Dist",[]))==dependencies[name],"dependency metadata")
                    seen.add(name)
                    output.append({"platform":manifest["platform"],"name":name,"version":m["Version"],"wheel_sha256":row["sha256"]})
            require(seen==set(expected),"complete distribution set")
    print(json.dumps({"commit":args.commit,"status":"local-packaging-check-passed","wheel_metadata":output,
        "matrix":matrix,"public_release_authorized":False,
        "remaining":["exact final integrated CI","owner acceptance of residual criteria",
                     "independent reviewer and real pilot","dedicated-host replication",
                     "legal and provenance review","public package naming and publication approval"],
        "scope":"metadata and artifact integrity rehearsal, not an RC approval or registry upload"},indent=2))

if __name__=="__main__":main()

"""Baseline workflow inventory and package-identity review; no upload."""
import json,sys,subprocess,re,tomllib,hashlib
from pathlib import Path
def git(*args):
    return subprocess.check_output(["git",*args],text=True).strip()
def main(out):
    base="b32ab6429af8c4a277a99dcb58422c45290c4b73"
    files=git("ls-tree","-r","--name-only",base,".github/workflows").splitlines()
    rows=[]
    for path in files:
        s=git("show",base+":"+path)
        actions=re.findall(r"(?m)^\s*(?:-\s*)?uses:\s*([^\s#]+)",s)
        remote=[x for x in actions if not x.startswith("./")]
        unpinned=[x for x in remote if not re.search(r"@[a-f0-9]{40}$",x)]
        rows.append({"path":path,"actions":len(remote),"unpinned":unpinned,"build_steps":sum("pip wheel" in x or "maturin build" in x for x in s.splitlines()),"checkout_count":s.count("actions/checkout@"),"read_only_contents":"contents: read" in s})
    packages=[]
    for p in ("packages/qcontract-core","packages/qcontract-native-api","packages/qcontract-native-engine/pyo3"):
        meta=tomllib.loads(git("show",base+":"+p+"/pyproject.toml"))
        packages.append({"path":p,"name":meta["project"]["name"],"version":meta["project"]["version"],"license":meta["project"].get("license"),"license_blob":git("rev-parse",base+":"+p+"/LICENSE")})
    root_license=git("rev-parse",base+":LICENSE")
    report={"schema":"qcontract.parallel-release-audit/v1","fronts":["F13","F14"],"baseline":base,"workflows":len(rows),"rows":rows,"packages":packages,"license_identity":all(x["license_blob"]==root_license for x in packages),"unpin_findings":[x for x in rows if x["unpinned"]],"scope":"static inventory only; no cache changes, no license clearance or registry reservation"}
    Path(out).write_text(json.dumps(report));print(json.dumps(report));assert len(rows)==22 and report["license_identity"]
if __name__=="__main__":main(sys.argv[1])

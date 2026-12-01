"""Collect scoped software component inventory and Cargo resolution metadata.

This is an inventory, not vulnerability clearance or complete shipped-code
SBOM. Cargo resolution includes build/dev/other-target packages. Licenses
are declarations only, and not an independent legal assessment.
"""
import json,pathlib,sys,subprocess

def main():
    root=pathlib.Path(sys.argv[1])
    cargo=root/"native-stage"
    metadata=json.loads(subprocess.check_output(
        ["cargo","metadata","--locked","--format-version","1","--manifest-path",str(cargo/"Cargo.toml")],
        text=True))
    locked=[]
    for p in metadata["packages"]:
        locked.append({"id":p["id"],"name":p["name"],"version":p["version"],
                       "source":p["source"],"license":p.get("license"),"license_file":p.get("license_file"),
                       "dependencies":[{"name":d["name"],"requirement":d["req"],
                                        "kind":d["kind"],"target":d["target"],"optional":d["optional"]}
                                       for d in p["dependencies"]]})
    locked.sort(key=lambda p:(p["name"],p["version"],p["id"]))
    resolution=metadata["resolve"]
    ids={p["id"] for p in locked}
    assert resolution and resolution["root"] in ids
    assert all(n["id"] in ids and set(n["dependencies"])<=ids for n in resolution["nodes"])
    python=json.loads((root/"v0-core-components.json").read_text(encoding="utf-8"))
    assert python["schema"]=="qcontract.python-components/v1"
    rows=python["components"]
    def normalize(name):return name.lower().replace("_","-").replace(".","-")
    names={normalize(p["name"]) for p in rows}
    assert {"qcontract-native-alpha-local","qcontract-p02-native-local","qcontract-p02-core-local"}<=names
    assert "qiskit" not in names
    manifest=json.loads((root/"bundle/manifest.json").read_text(encoding="utf-8"))
    out={"schema":"qcontract.component-inventory/v1","commit":manifest["commit"],
         "wheel_hashes":manifest["wheels"],"python":rows,"rust":locked,
         "cargo_resolution":{"root":resolution["root"],"nodes":resolution["nodes"]},
         "scope":"installed core Python metadata and full locked Cargo resolution; not target-specific shipped-code SBOM",
         "limitations":["optional interop and legacy Python extras excluded","no vulnerability or license clearance",
                        "Cargo graph includes dependencies not necessarily linked into wheel"]}
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=="__main__":main()

"""Validate a proposed public dependency graph; no build, registration or upload."""
import json,sys,tomllib,hashlib
from pathlib import Path
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version
from packaging.specifiers import SpecifierSet
ROOT=Path(__file__).resolve().parents[2]
def main(out):
    spec=json.loads((ROOT/"docs/qcontract/r12-distribution-proposal.json").read_text())
    packages=spec["packages"]
    names={canonicalize_name(p["proposed_name"]):p for p in packages}
    assert len(names)==len(packages)==3
    rows=[]
    for p in packages:
        source=ROOT/p["source"]/"pyproject.toml";m=tomllib.loads(source.read_text())["project"]
        assert m["name"]==p["local_name"]
        assert m["version"]==p["local_version"]
        assert Version(p["proposed_version"]).is_prerelease
        assert SpecifierSet(m["requires-python"])==SpecifierSet(">=3.12,<3.13")
        assert m["license"]=="Apache-2.0"
        for r in p["proposed_requirements"]:
            dep=Requirement(r)
            if canonicalize_name(dep.name) in names:
                target=names[canonicalize_name(dep.name)]
                assert dep.specifier.contains(target["proposed_version"],prereleases=True)
                assert str(dep.specifier)=="=="+target["proposed_version"]
        rows.append({"name":m["name"],"local_version":m["version"],"proposed_name":p["proposed_name"],"proposed_version":p["proposed_version"],"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"requires_python":m["requires-python"],"proposed_requirements":p["proposed_requirements"]})
    assert spec["public_release_authorized"] is False
    assert spec["registry_availability_verified"] is False
    assert spec["proposed_import"]=="qcontract"
    assert packages[0]["optional_native"]==[packages[1]["proposed_name"]+"=="+packages[1]["proposed_version"]]
    assert packages[1]["proposed_requirements"]==["numpy>=1.26,<3",packages[2]["proposed_name"]+"=="+packages[2]["proposed_version"]]
    assert packages[2]["proposed_requirements"]==[]
    report={"schema":"qcontract.r12-distribution-plan/v1","status":"proposal-validated","packages":rows,"scope":"static dependency graph against source metadata; no rewritten/built public wheel, registry lookup or release"}
    Path(out).write_text(json.dumps(report,indent=2));print(json.dumps(report))
if __name__=="__main__":main(sys.argv[1])

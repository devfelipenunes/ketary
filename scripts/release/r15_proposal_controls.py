"""Static proposal qualification only; never build or publish wheels."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tomllib
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import Version

ROOT = Path(__file__).resolve().parents[2]
NAMES = ("qcontract", "qcontract-native-runtime", "qcontract-native-engine")
SOURCES = ("packages/qcontract-core", "packages/qcontract-native-api",
           "packages/qcontract-native-engine/pyo3")
PROFILES = ("core", "native", "interop", "combined")

def require(condition, message):
    if not condition:
        raise ValueError(message)

def validate(spec, source):
    require(spec["schema"] == "qcontract.public-distribution-proposal/v1", "schema")
    require(spec["public_release_authorized"] is False, "release authorization")
    require(spec["registry_availability_verified"] is False, "registry status")
    require(spec["proposed_import"] == "qcontract", "public import")
    packages = spec["packages"]
    require(tuple(p["proposed_name"] for p in packages) == NAMES, "identity")
    require(tuple(p["source"] for p in packages) == SOURCES, "source identity")
    versions = {p["proposed_version"] for p in packages}
    require(len(versions) == 1, "synchronized versions")
    version = next(iter(versions))
    require(Version(version).is_prerelease and str(Version(version)) == version, "alpha version")
    require(packages[0]["proposed_requirements"] == [], "core dependencies")
    require(packages[0]["optional_native"] == [NAMES[1] + "==" + version], "native extra")
    require(packages[1]["proposed_requirements"] ==
            ["numpy>=1.26,<3", NAMES[2] + "==" + version], "runtime requirements")
    require(packages[2]["proposed_requirements"] == [], "engine dependencies")
    require(all("optional_native" not in p for p in packages[1:]), "extra owner")
    for p, m in zip(packages, source, strict=True):
        require(m["name"] == p["local_name"] and m["version"] == p["local_version"], "local identity")
        require(SpecifierSet(m["requires-python"]) == SpecifierSet(">=3.12,<3.13"), "python scope")
        require(m["license"] == "Apache-2.0", "license metadata")
    require(source[0].get("dependencies") == [], "source core dependencies")
    require(source[0].get("scripts", {}).get("qcontract") == "qcontract.preview_cli:main", "CLI")
    require(source[0].get("optional-dependencies", {}).get("interop") ==
            ["qiskit==2.6.2", "qiskit-qasm3-import==0.6.0"], "interop extra")
    require(source[1].get("optional-dependencies", {}).get("qiskit") == ["qiskit==2.6.2"], "runtime extra")
    graph = {p["proposed_name"]: list(p["proposed_requirements"]) for p in packages}
    interop = source[0]["optional-dependencies"]["interop"]
    profiles = {}
    for profile in PROFILES:
        pending = [NAMES[0] + "==" + version]
        if profile in ("native", "combined"):
            pending += packages[0]["optional_native"]
        if profile in ("interop", "combined"):
            pending += interop
        seen = {}
        while pending:
            req = Requirement(pending.pop())
            name = canonicalize_name(req.name)
            require(not req.marker and not req.url and not req.extras, "unexpected requirement form")
            if name in seen:
                require(seen[name] == str(req.specifier), "conflicting constraints")
                continue
            seen[name] = str(req.specifier)
            if name in graph:
                require(str(req.specifier) == "==" + version, "exact internal pin")
                pending += graph[name]
        profiles[profile] = dict(sorted(seen.items()))
    expected = {
        "core": {NAMES[0]},
        "native": set(NAMES) | {"numpy"},
        "interop": {NAMES[0], "qiskit", "qiskit-qasm3-import"},
        "combined": set(NAMES) | {"numpy", "qiskit", "qiskit-qasm3-import"},
    }
    for profile, names in expected.items():
        require(set(profiles[profile]) == names, "profile closure " + profile)
    return profiles

def main(out):
    spec = json.loads((ROOT / "docs/qcontract/r12-distribution-proposal.json").read_text())
    source = [tomllib.loads((ROOT / p / "pyproject.toml").read_text())["project"] for p in SOURCES]
    profiles = validate(spec, source)
    # Every mutation is isolated. No source package is changed on disk.
    def set_package(s, i, field, value):
        s["packages"][i][field] = value
    mutants = [
        ("release_flag", lambda s,m: s.update(public_release_authorized=True)),
        ("registry_flag", lambda s,m: s.update(registry_availability_verified=True)),
        ("import_alias", lambda s,m: s.update(proposed_import="other")),
        ("schema", lambda s,m: s.update(schema="unknown")),
        ("name_collision", lambda s,m: set_package(s,1,"proposed_name",NAMES[0])),
        ("source_swap", lambda s,m: set_package(s,0,"source",SOURCES[1])),
        ("version_skew", lambda s,m: set_package(s,1,"proposed_version","0.1.0a2")),
        ("core_leak", lambda s,m: set_package(s,0,"proposed_requirements",["numpy"])),
        ("native_loose_pin", lambda s,m: set_package(s,0,"optional_native",[NAMES[1]+">=0.1.0a1"])),
        ("engine_missing", lambda s,m: set_package(s,1,"proposed_requirements",["numpy>=1.26,<3"])),
        ("engine_cycle", lambda s,m: set_package(s,2,"proposed_requirements",[NAMES[0]+"==0.1.0a1"])),
        ("wrong_extra_owner", lambda s,m: set_package(s,1,"optional_native",[])),
        ("python_drift", lambda s,m: m[0].update({"requires-python":">=3.13"})),
        ("license_drift", lambda s,m: m[1].update(license="MIT")),
        ("source_identity", lambda s,m: m[2].update(version="9.9")),
        ("cli_drift", lambda s,m: m[0]["scripts"].update(qcontract="other:main")),
        ("interop_lost", lambda s,m: m[0]["optional-dependencies"].update(interop=[])),
        ("runtime_extra_lost", lambda s,m: m[1]["optional-dependencies"].update(qiskit=[])),
    ]
    results = []
    for name, change in mutants:
        candidate, metadata = deepcopy(spec), deepcopy(source)
        change(candidate, metadata)
        try:
            validate(candidate, metadata)
        except ValueError as exc:
            results.append({"case": name, "rejected": True, "reason": str(exc)})
        else:
            raise RuntimeError("accepted defective proposal: " + name)
    report = {"schema": "qcontract.r15-proposal-controls/v1",
              "scope": "static direct-dependency closure only; not pip resolution or wheel installation",
              "profiles": profiles, "negative_controls": results,
              "counts": {"profiles": len(profiles), "mutants_rejected": len(results)}}
    Path(out).write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report["counts"]))

if __name__ == "__main__":
    main(sys.argv[1])

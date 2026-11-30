"""Validate the chosen local Alpha distribution identities; no upload."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib

ROOT=Path(__file__).resolve().parents[2]
LAB=ROOT/"research/native_contract_engine"

def project(path):
    return tomllib.loads(path.read_text(encoding="utf-8"))["project"]

def main():
    core=project(ROOT/"packages/qcontract-core/pyproject.toml")
    legacy=project(ROOT/"pyproject.toml")
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        alpha=root/"alpha";crate=root/"crate"
        subprocess.run([sys.executable,str(LAB/"stage_alpha.py"),str(alpha)],check=True,stdout=subprocess.DEVNULL)
        subprocess.run([sys.executable,str(LAB/"alpha/stage_native.py"),str(crate)],check=True,stdout=subprocess.DEVNULL)
        native=project(alpha/"pyproject.toml")
        extension=project(crate/"pyproject.toml")
        baseline=json.loads((ROOT/"docs/qcontract/v0-api-baseline.json").read_text(encoding="utf-8"))
        for key,p in (("core",core),("native",native),("native_extension",extension)):
            assert p["name"]==baseline[key]["distribution"] and p["version"]==baseline[key]["version"]
            assert p["requires-python"]==">=3.12,<3.13" and p["license"]=="Apache-2.0"
        assert core["dependencies"]==[]
        assert native["dependencies"]==["numpy>=1.26,<3","qcontract-native-alpha-local==0.1.0"]
        assert core["optional-dependencies"]["interop"]==["qiskit==2.6.2","qiskit-qasm3-import==0.6.0"]
        assert native["optional-dependencies"]["qiskit"]==["qiskit==2.6.2"]
        assert core["scripts"]=={"qcontract-preview":"qcontract_v0_preview.preview_cli:main"}
        assert legacy["name"]=="ketary" and "qiskit==2.6.2" in legacy["dependencies"]
        assert (alpha/"src/qcontract/__init__.py").is_file()
        crate_config=tomllib.loads((crate/"pyproject.toml").read_text(encoding="utf-8"))
        assert crate_config["tool"]["maturin"]["module-name"]=="qcontract_native_alpha"
        print(json.dumps({"status":"passed","product":"QContract","profiles":{
            "core":{"distribution":core["name"],"version":core["version"],"import":"qcontract_v0_preview"},
            "native":{"distribution":native["name"],"version":native["version"],"import":"qcontract"},
            "private_extension":{"distribution":extension["name"],"version":extension["version"],"import":"qcontract_native_alpha"},
            "historical_root":{"distribution":legacy["name"],"version":legacy["version"],"import":"ketary"}},
            "requires_python":">=3.12,<3.13","public_registry_authorized":False,
            "scope":"local Alpha identity freeze; no public namespace, tag or stable API promise"}))

if __name__=="__main__":main()

"""Read-only public-name packaging candidate; no registry/tag operations.

Preserve the canonical source and local compatibility baseline. Only the
staged metadata and package-index README differ. Test the actual candidate
wheel in a fresh CPython 3.12 environment, not an editable checkout.
"""
from email.parser import BytesParser
from pathlib import Path
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
import hashlib
import json
import os
import runpy
import subprocess
import sys
import tempfile
import tomllib
import venv
import zipfile

ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / "research/qcontract_v0/stage_preview.py"
SOURCE = ROOT / "packages/qcontract-core/src/qcontract_v0_preview"
AUDIT = runpy.run_path(str(ROOT / "scripts/release/audit_alpha_matrix.py"))

def run(*args, **kwargs):
    subprocess.run(list(map(str, args)), check=True, **kwargs)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    assert sys.version_info[:2] == (3, 12)
    output = ROOT / "public-core-rehearsal"
    output.mkdir(exist_ok=False)
    env = dict(os.environ, SOURCE_DATE_EPOCH="1700000000")
    with tempfile.TemporaryDirectory() as td:
        stage = Path(td) / "source"
        run(sys.executable, STAGE, stage)
        metadata = stage / "pyproject.toml"
        original = metadata.read_text(encoding="utf-8")
        assert original.count('name = "qcontract-v0-preview-local"') == 1
        assert original.count('description = "Local experimental QContract core-only qualification"') == 1
        candidate = original.replace('name = "qcontract-v0-preview-local"', 'name = "qcontract"').replace(
            'description = "Local experimental QContract core-only qualification"',
            'description = "Experimental contract-first quantum verification for Python"\nreadme = "README.md"')
        metadata.write_text(candidate, encoding="utf-8")
        config = tomllib.loads(candidate)["project"]
        assert config["name"] == "qcontract" and config["version"] == "0.1.0a0"
        assert config["dependencies"] == []
        (stage / "README.md").write_text(
            "# QContract — experimental core Alpha\n\n"
            "Specify mathematical intent and verify bounded ideal quantum programs in Python 3.12. "
            "The import is `qcontract_v0_preview`; the CLI is `qcontract-preview`. "
            "No mandatory dependencies. Qiskit is optional for static interoperability. "
            "The Clifford verifier admits Transition and StateEigen up to 1024 wires within logical quotas. "
            "This is not arbitrary quantum simulation, hardware correctness, a sandbox, or a production guarantee. "
            "The separate experimental native facade is not included in this distribution. "
            "Do not install alongside the historical local core distribution, which owns the same import files.\n",
            encoding="utf-8")
        run(sys.executable, "-m", "build", "--no-isolation", "--outdir", output, stage, env=env)
        wheel, = output.glob("*.whl")
        sdist, = output.glob("*.tar.gz")
        assert wheel.name == "qcontract-0.1.0a0-py3-none-any.whl"
        assert sdist.name == "qcontract-0.1.0a0.tar.gz"
        original_record_rows = AUDIT["wheel_record"](wheel.read_bytes())
        # Reuse the qualified canonical pure-wheel normalization. Only ZIP
        # metadata and METADATA line endings may change; RECORD is recomputed.
        run(sys.executable, ROOT / "research/native_contract_engine/alpha/wheel_normalization.py", wheel)
        run(sys.executable, "-m", "twine", "check", "--strict", wheel, sdist)
        record_rows = AUDIT["wheel_record"](wheel.read_bytes())
        assert original_record_rows == record_rows
        with zipfile.ZipFile(wheel) as z:
            assert z.testzip() is None
            names = z.namelist()
            source = {f"qcontract_v0_preview/{p.name}": p.read_bytes()
                      for p in SOURCE.iterdir() if p.is_file() and (p.suffix == ".py" or p.name == "py.typed")}
            actual = {n: z.read(n) for n in names if n.startswith("qcontract_v0_preview/")}
            assert source == actual, "source bytes or membership changed"
            assert all(n.startswith("qcontract_v0_preview/") or n.startswith("qcontract-0.1.0a0.dist-info/") for n in names)
            assert not any(n.startswith("qcontract/") for n in names)
            meta, = [n for n in names if n.endswith(".dist-info/METADATA")]
            m = BytesParser().parsebytes(z.read(meta))
            assert m["Name"] == "qcontract" and m["Version"] == "0.1.0a0"
            assert SpecifierSet(m["Requires-Python"]) == SpecifierSet(">=3.12,<3.13")
            assert m["License-Expression"] == "Apache-2.0"
            assert {str(Requirement(x)) for x in m.get_all("Requires-Dist", [])} == {
                str(Requirement('qiskit==2.6.2; extra == "interop"')),
                str(Requirement('qiskit-qasm3-import==0.6.0; extra == "interop"'))}
            license_path, = [n for n in names if n.endswith("/licenses/LICENSE")]
            assert z.read(license_path) == (ROOT / "packages/qcontract-core/LICENSE").read_bytes()
        target = Path(td) / "venv"
        venv.EnvBuilder(with_pip=True, system_site_packages=False).create(target)
        py = target / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        run(py, "-m", "pip", "--disable-pip-version-check", "install", "--no-index", "--no-deps", wheel)
        run(py, "-m", "pip", "check")
        run(py, "-I", "-c", "from importlib.metadata import version, packages_distributions; assert version('qcontract') == '0.1.0a0'; assert packages_distributions()['qcontract_v0_preview'] == ['qcontract']")
        for name in ("qualify_preview.py", "qualify_first_use.py", "check_installed_docs.py"):
            with (output / (name + ".log")).open("w", encoding="utf-8") as out:
                run(py, "-I", ROOT / "research/qcontract_v0" / name, stdout=out)
        result = {"status": "passed", "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                  "distribution": "qcontract", "version": "0.1.0a0", "import": "qcontract_v0_preview",
                  "source_members": len(source), "record_rows": record_rows, "wheel_sha256": sha(wheel),
                  "sdist_sha256": sha(sdist), "public_release_authorized": False,
                  "scope": "candidate name only; no native distribution, registry upload, tag, namespace rename or owner approval"}
        (output / "identity.json").write_text(json.dumps(result, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()

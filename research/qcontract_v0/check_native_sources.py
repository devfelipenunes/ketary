"""Guard the owned facade and deterministic staged native source trees.

Run before compilation; this does not establish native binary reproducibility.
No dependency installation and no execution of staged runtime code.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib

ROOT=Path(__file__).resolve().parents[2]
LAB=ROOT/"research/native_contract_engine"
OWNER=ROOT/"packages/qcontract-native-api"

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def snapshot(root):
    return {p.relative_to(root).as_posix():sha(p) for p in root.rglob("*") if p.is_file()}

def stage(script,dest):
    return json.loads(subprocess.check_output([sys.executable,str(script),str(dest)],cwd=ROOT))

def main():
    assert not (LAB/"pyo3").exists()
    assert (ROOT/"packages/qcontract-native-engine/pyo3/Cargo.toml").is_file()
    assert not any((LAB/"alpha"/p).exists() for p in ("api.py","api.pyi"))
    assert (OWNER/"pyproject.toml").is_file()
    assert not (OWNER/"runtime_sources").exists()
    assert not (OWNER/"api.py").exists() and not (OWNER/"api.pyi").exists()
    closure=json.loads((ROOT/"docs/qcontract/native-source-closure.json").read_text(encoding="utf-8"))
    assert len(closure["canonical_files"])==36
    assert all(not (ROOT/row["path"]).exists() for row in closure["retired_files"])
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        a,b=root/"a",root/"b"
        one=stage(LAB/"stage_alpha.py",a)
        two=stage(LAB/"stage_alpha.py",b)
        assert one==two and snapshot(a)==snapshot(b)
        manifest=one["manifest"]
        assert one["modules"]==32 and len(manifest)==33
        pkg=a/"src/_qcontract_native_api"
        canonical=OWNER/"src/_qcontract_native_api"
        assert {p.relative_to(canonical).as_posix() for p in canonical.rglob("*") if p.is_file() and p.suffix in (".py",".pyi")}=={p.relative_to(pkg).as_posix() for p in pkg.rglob("*") if p.is_file() and p.suffix in (".py",".pyi")}
        for p in canonical.rglob("*.py"):
            assert p.read_text(encoding="utf-8")==(pkg/p.relative_to(canonical)).read_text(encoding="utf-8")
        assert (a/"pyproject.toml").read_bytes()==(OWNER/"pyproject.toml").read_bytes()
        assert json.loads((pkg/"runtime-manifest.json").read_bytes())==manifest
        for name,row in manifest.items():
            if name=="public_api":
                assert sha(pkg/"__init__.py")==row["source_sha256"]
                assert sha(pkg/"__init__.pyi")==row["stub_sha256"]
            else:
                assert sha(pkg/"_core"/(name+".py"))==row["runtime_sha256"]
                assert row["source_sha256"]==row["runtime_sha256"]
        c,d=root/"c",root/"d"
        first=stage(LAB/"alpha/stage_native.py",c)
        second=stage(LAB/"alpha/stage_native.py",d)
        assert first==second and snapshot(c)==snapshot(d)
        assert set(first)==set(snapshot(c)) and len(first)==9
        assert all(sha(c/name)==row["staged_sha256"]==row["source_sha256"] for name,row in first.items())
        checkpoint=json.loads((ROOT/"docs/qcontract/native-crate-source-checkpoint.json").read_text(encoding="utf-8"))
        assert checkpoint["reference_commit"]=="b32ab6429af8c4a277a99dcb58422c45290c4b73"
        assert {name:row["staged_sha256"] for name,row in first.items()}==checkpoint["qualified_staged_sha256"]
        assert all((ROOT/"packages/qcontract-native-engine/pyo3"/name).read_text(encoding="utf-8").encode()==(c/name).read_bytes() for name in first)
        cfg=tomllib.loads((c/"Cargo.toml").read_text(encoding="utf-8"))
        assert cfg["package"]["publish"] is False
        assert cfg["lib"]["name"]=="qcontract_native_alpha"
        print(json.dumps({"runtime_modules":32,"native_crate_files":9,
                          "repeat_stage_equal":True,"tracked_runtime_modules":32,"scope":"source and metadata, not binary reproduction"}))

if __name__=="__main__":main()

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
    assert all((OWNER/p).is_file() for p in ("api.py","api.pyi","pyproject.toml"))
    runtime=OWNER/"runtime_sources"
    import ast
    assert len(list(runtime.glob("*.py")))==32
    for p in runtime.glob("*.py"):
        shim=(LAB/p.name).read_text(encoding="utf-8")
        # Compatibility shims must contain no independent math implementation.
        expected='"""Historical import entrypoint; authoritative source is under packages/."""\nfrom pathlib import Path as _QContractSourcePath\n_qcontract_source = _QContractSourcePath(__file__).resolve().parents[2] / "packages/qcontract-native-api/runtime_sources/'+p.name+'"\nexec(compile(_qcontract_source.read_bytes(), str(_qcontract_source), "exec"), globals())\ndel _qcontract_source, _QContractSourcePath\n'
        assert shim==expected
        ast.parse(p.read_bytes())
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        a,b=root/"a",root/"b"
        one=stage(LAB/"stage_alpha.py",a)
        two=stage(LAB/"stage_alpha.py",b)
        assert one==two and snapshot(a)==snapshot(b)
        manifest=one["manifest"]
        assert one["modules"]==32 and len(manifest)==33
        pkg=a/"src/_qcontract_native_api"
        assert (pkg/"__init__.py").read_bytes()==(OWNER/"api.py").read_bytes()
        canonical=OWNER/"src/_qcontract_native_api"
        assert {p.relative_to(canonical).as_posix() for p in canonical.rglob("*") if p.is_file() and p.suffix in (".py",".pyi")}=={p.relative_to(pkg).as_posix() for p in pkg.rglob("*") if p.is_file() and p.suffix in (".py",".pyi")}
        for p in canonical.rglob("*.py"):
            assert p.read_text(encoding="utf-8")==(pkg/p.relative_to(canonical)).read_text(encoding="utf-8")
        assert (pkg/"__init__.pyi").read_bytes()==(OWNER/"api.pyi").read_bytes()
        assert (a/"pyproject.toml").read_bytes()==(OWNER/"pyproject.toml").read_bytes()
        assert json.loads((pkg/"runtime-manifest.json").read_bytes())==manifest
        for name,row in manifest.items():
            if name=="public_api":
                assert sha(pkg/"__init__.py")==row["source_sha256"]
                assert sha(pkg/"__init__.pyi")==row["stub_sha256"]
            else:
                assert sha(pkg/"_core"/(name+".py"))==row["runtime_sha256"]
                assert hashlib.sha256((runtime/(name+".py")).read_text(encoding="utf-8").encode()).hexdigest()==row["source_sha256"]
        c,d=root/"c",root/"d"
        first=stage(LAB/"alpha/stage_native.py",c)
        second=stage(LAB/"alpha/stage_native.py",d)
        assert first==second and snapshot(c)==snapshot(d)
        assert set(first)==set(snapshot(c)) and len(first)==9
        assert all(sha(c/name)==row["staged_sha256"] for name,row in first.items())
        cfg=tomllib.loads((c/"Cargo.toml").read_text(encoding="utf-8"))
        assert cfg["package"]["publish"] is False
        assert cfg["lib"]["name"]=="qcontract_native_alpha"
        print(json.dumps({"runtime_modules":32,"native_crate_files":9,
                          "repeat_stage_equal":True,"tracked_runtime_modules":32,"scope":"source and metadata, not binary reproduction"}))

if __name__=="__main__":main()

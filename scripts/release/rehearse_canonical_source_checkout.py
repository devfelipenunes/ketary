"""Build from a migrated source checkout, preserving the tested baseline.

Generate a reviewable Git patch in a disposable worktree. Do not commit,
push, rewrite archived evidence, or modify the real checkout's sources.
The native runtime extraction remains an explicit separate gate.
"""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import venv

from rehearse_unified_namespace import ROOT, OLD, NATIVE, build, interpreter, run, smoke
from qualify_relocated_runtime import audit_record


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *map(str,args)])


def edit(path, old, new, count=None):
    text=path.read_text(encoding="utf-8")
    if count is not None and text.count(old)!=count:
        raise ValueError((str(path),old,text.count(old)))
    path.write_bytes(text.replace(old,new).encode("utf-8"))


def migrate(root):
    core=root/"packages/qcontract-core"
    src=core/"src"
    assert not (src/"qcontract").exists()
    (src/OLD).rename(src/"qcontract")
    pkg=src/"qcontract"
    edit(core/"pyproject.toml",OLD,"qcontract")
    edit(core/"pyproject.toml","qcontract-v0-preview-local","qcontract-p02-core-local",1)
    edit(core/"pyproject.toml","qcontract-preview","qcontract",1)
    edit(pkg/"bridge.py","from qcontract import ","from "+NATIVE+" import ",2)
    edit(pkg/"bridge.py","import qcontract as q","import "+NATIVE+" as q",1)
    edit(pkg/"preview.py",'find_spec("qcontract")','find_spec("'+NATIVE+'")',1)
    exports=json.loads((root/"docs/qcontract/v0-api-baseline.json").read_text(encoding="utf-8"))["core"]["exports"]
    init=pkg/"__init__.py"
    init.write_bytes((init.read_text(encoding="utf-8")+"\n__all__ = "+repr(exports)+"\n").encode("utf-8"))
    for p in pkg.rglob("*.py"):
        edit(p,OLD,"qcontract")
        for node in ast.walk(ast.parse(p.read_bytes())):
            if isinstance(node,ast.ImportFrom) and node.level==0:
                assert (node.module or "").split(".")[0]!=OLD
            if isinstance(node,ast.Import):
                assert all(x.name.split(".")[0]!=OLD for x in node.names)
    # Move the private backend ownership into the source metadata and
    # extraction recipe. No post-build/post-stage namespace relocation.
    native=root/"packages/qcontract-native-api/pyproject.toml"
    edit(native,"qcontract-alpha-local","qcontract-p02-native-local",1)
    edit(native,'include = ["qcontract*"]','include = ["'+NATIVE+'*"]',1)
    edit(native,'\nqcontract = [','\n'+NATIVE+' = [',1)
    staging=root/"research/native_contract_engine/stage_alpha.py"
    edit(staging,'dest/"src"/"qcontract"','dest/"src"/"'+NATIVE+'"',1)
    edit(staging,'"distribution":"qcontract-alpha-local"','"distribution":"qcontract-p02-native-local"',1)
    edit(staging,'"import":"qcontract"','"import":"'+NATIVE+'"',1)
    # This source-only research path is not shipped in either wheel.
    edit(root/"research/qcontract_v0/__init__.py","src/"+OLD,"src/qcontract",1)


def references(root, needle):
    args=["git","-C",str(root),"grep","-l","-I","-F",needle,"--","*.py","*.toml","*.yml","*.yaml","*.md","*.json"]
    result=subprocess.run(args,capture_output=True,text=True)
    assert result.returncode in (0,1),result.stderr
    return sorted(result.stdout.splitlines())


def main():
    qualified=ROOT/"qcontract-qualification"
    bundle=qualified/"p02-candidate-bundle"
    manifest=json.loads((bundle/"manifest.json").read_text(encoding="utf-8"))
    commit=git(ROOT,"rev-parse","HEAD").decode().strip()
    assert manifest["commit"]==commit
    with tempfile.TemporaryDirectory(prefix="qc-source-") as tmp:
        work=Path(tmp)
        checkout=work/"tree"
        git(ROOT,"worktree","add","--detach",checkout,commit)
        try:
            migrate(checkout)
            paths=["packages/qcontract-core/src","packages/qcontract-core/pyproject.toml",
                   "packages/qcontract-native-api/pyproject.toml",
                   "research/native_contract_engine/stage_alpha.py","research/qcontract_v0/__init__.py"]
            git(checkout,"add","-A","--",*paths)
            patch=git(checkout,"diff","--cached","--binary","--find-renames","--no-ext-diff")
            assert patch
            patch_path=qualified/"p02-canonical-source.patch"
            patch_path.write_bytes(patch)
            git(ROOT,"apply","--check",patch_path)
            inventory={needle:references(checkout,needle) for needle in
                       (OLD,"qcontract-v0-preview-local","qcontract-preview",
                        "qcontract-alpha-local","from qcontract import","import qcontract")}
            # Build core straight from the migrated tracked source tree.
            core=build(checkout/"packages/qcontract-core",work/"core-wheel")
            # The private native package is extracted at its new identity
            # directly; its extraction itself is not yet eliminated.
            native_src=work/"native-source"
            run(sys.executable,checkout/"research/native_contract_engine/stage_alpha.py",native_src)
            assert (native_src/"src"/NATIVE).is_dir()
            assert not (native_src/"src/qcontract").exists()
            native=build(native_src,work/"native-wheel")
            wheels={}
            for w in (core,native):
                raw=w.read_bytes()
                expected=bundle/w.name
                assert raw==expected.read_bytes(),("source build differs",w.name)
                digest=hashlib.sha256(raw).hexdigest()
                assert digest==next(r["sha256"] for r in manifest["wheels"] if r["file"]==w.name)
                wheels[w.name]={"sha256":digest,"record_entries":audit_record(w)}
            env=work/"venv"
            venv.EnvBuilder(with_pip=True,system_site_packages=False).create(env)
            exe=interpreter(env)
            run(exe,"-m","pip","install","--no-index","--no-deps",core)
            run(exe,"-m","pip","check")
            result=smoke(exe,"qcontract",NATIVE)
            report={"status":"passed","commit":commit,"direct_core_build":True,
                    "native_identity_extraction":True,"native_extraction_removed":False,
                    "pure_wheels_equal_to_tested_candidate":wheels,
                    "source_patch_sha256":hashlib.sha256(patch).hexdigest(),
                    "patch_applies_cleanly":True,"core_smoke":result,
                    "remaining_consumer_inventory":inventory,
                    "canonical_sources_committed":False,"public_release_authorized":False,
                    "scope":"disposable migrated source checkout; consumer migration and native extraction remain open"}
            (qualified/"p02-canonical-source.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
            print(json.dumps({"status":"passed","direct_core_build":True,
                              "matching_pure_wheels":len(wheels),
                              "remaining_reference_file_counts":{k:len(v) for k,v in inventory.items()}}))
        finally:
            git(ROOT,"worktree","remove","--force",checkout)


if __name__=="__main__":
    main()

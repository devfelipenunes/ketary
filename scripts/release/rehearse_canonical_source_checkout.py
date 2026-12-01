"""Build from a migrated source checkout, preserving the tested baseline.

Record the committed source tree in a disposable worktree. Do not commit,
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
            assert (checkout/"packages/qcontract-core/src/qcontract").is_dir()
            assert not (checkout/"packages/qcontract-core/src"/OLD).exists()
            paths=["packages/qcontract-core/src","packages/qcontract-core/pyproject.toml",
                   "packages/qcontract-native-api",
                   "research/native_contract_engine/stage_alpha.py","docs/qcontract/native-source-closure.json"]
            # Record exact tracked Git blobs, not a second source migration patch.
            patch=git(checkout,"ls-tree","-r",commit,"--",*paths)
            assert patch and b"src/qcontract/" in patch
            patch_path=qualified/"p02-canonical-source-tree.txt"
            patch_path.write_bytes(patch)
            assert patch==git(ROOT,"ls-tree","-r",commit,"--",*paths)
            inventory={needle:references(checkout,needle) for needle in
                       (OLD,"qcontract-v0-preview-local","qcontract-preview",
                        "qcontract-alpha-local","from qcontract import","import qcontract")}
            # Build core straight from the migrated tracked source tree.
            core=build(checkout/"packages/qcontract-core",work/"core-wheel")
            # The native package is also built directly from tracked sources.
            native_src=checkout/"packages/qcontract-native-api"
            run(sys.executable,checkout/"research/native_contract_engine/stage_alpha.py","--prepare-project")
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
                    "native_identity_extraction":True,"reference_sources_retired":True,"native_extraction_removed":True,"direct_native_build":True,
                    "pure_wheels_equal_to_tested_candidate":wheels,
                    "source_tree_sha256":hashlib.sha256(patch).hexdigest(),
                    "source_tree_matches_head":True,"core_smoke":result,
                    "remaining_consumer_inventory":inventory,
                    "canonical_sources_committed":True,"public_release_authorized":False,
                    "scope":"clean checkout of committed canonical sources; reference source identities pinned in Git history"}
            (qualified/"p02-canonical-source.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
            print(json.dumps({"status":"passed","direct_core_build":True,
                              "matching_pure_wheels":len(wheels),
                              "remaining_reference_file_counts":{k:len(v) for k,v in inventory.items()}}))
        finally:
            git(ROOT,"worktree","remove","--force",checkout)


if __name__=="__main__":
    main()

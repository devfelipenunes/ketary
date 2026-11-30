"""Rehearse recovery between two previously qualified local builds on Linux.
Same distribution versions, distinct exact core wheel hashes; no public upload.
"""
import hashlib,json,os,subprocess,sys,tempfile,venv,runpy
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
LAB=ROOT/"research/qcontract_v0"
INSTALLER=LAB/"install_bundle.py"
BASE="ac6874868c916034f30251107ba647ac102eb972"
CANDIDATE="7e5b0da326f58bc6021ce08355b37d559f74dfbc"
EXPECTED={
    BASE:"e10332d9928530ff41b8fffb95c2de94c764b17d8bd24de765f6cae0a1cb7cd9",
    CANDIDATE:"0250af8648b368e1e7a6343e369addad59909effaf8142d9061faf0b3ab6a4ab",
}
NATIVE="7768408b76bcc74ccff3ed8012b428ee9ea87a20e249a60a97488fd8e98f143c"
FACADE="4d2df97a51594b4738d6050eef3f632cab180f8e1052b5e2188ee64bb984a66c"

def checked(bundle,commit):
    m,paths=runpy.run_path(str(INSTALLER))["checked_files"](bundle)
    assert m["commit"]==commit
    assert {r["sha256"] for r in m["wheels"]}=={NATIVE,FACADE,EXPECTED[commit]}
    return m

def run(exe,*args):
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1")
    return subprocess.check_output([str(exe),"-I",*map(str,args)],cwd=ROOT,env=env,text=True,timeout=180)

def install(directory,bundle):
    venv.EnvBuilder(with_pip=True,system_site_packages=False).create(directory)
    exe=directory/"bin/python"
    run(exe,"-m","pip","install","--only-binary=:all:","--no-deps","pip==26.3")
    run(exe,INSTALLER,bundle,"--constraints",ROOT/"constraints/linux-py312.txt")
    return exe

def smoke(exe):
    report=json.loads(run(exe,LAB/"qualify_native_preview.py"))
    assert report["families"]==10 and report["qiskit_installed"] is False
    assert all(r["status"]=="PASS" for r in report["identity"])
    code="import hashlib,pathlib,qcontract_v0_preview as c; print(hashlib.sha256(pathlib.Path(c.__file__).with_name('engine_selection.py').read_bytes()).hexdigest())"
    return {"report":report,"installed_router_sha256":run(exe,"-c",code).strip()}

def main():
    assert sys.platform=="linux" and sys.version_info[:2]==(3,12)
    before,after=map(lambda p:Path(p).resolve(),sys.argv[1:])
    checked(before,BASE);checked(after,CANDIDATE)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        old=install(root/"old",before)
        a=smoke(old)
        new=install(root/"new",after)
        b=smoke(new)
        restored=smoke(old)
        assert a==restored and a["installed_router_sha256"]!=b["installed_router_sha256"]
        assert a["report"]==b["report"]
        recreated=install(root/"recreated",before)
        assert smoke(recreated)==a
        print(json.dumps({"status":"passed","baseline":BASE,"candidate":CANDIDATE,
             "baseline_router":a["installed_router_sha256"],"candidate_router":b["installed_router_sha256"],
             "switch_back":True,"recreated_previous":True,"families":10,
             "scope":"same-version local build rollback on Linux; no cross-version or registry claim"}))

if __name__=="__main__":main()

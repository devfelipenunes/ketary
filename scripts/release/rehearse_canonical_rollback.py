"""Rollback between two qualified canonical Linux bundles, never publish."""
import hashlib,json,os,subprocess,sys,tempfile,venv,runpy,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
LAB=ROOT/"research/qcontract_v0"
INSTALLER=LAB/"install_bundle.py"
BASE="a29a23f81870252d30700afe9320ca7280252b04"
CANDIDATE="0900fde4248165218f37ff992f065a6119dda4b3"
def check(bundle,commit):
    manifest,paths=runpy.run_path(str(INSTALLER))["checked_files"](bundle)
    assert manifest["commit"]==commit
    return manifest,paths
def run(exe,*args):
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1")
    return subprocess.check_output([str(exe),"-I",*map(str,args)],cwd=ROOT,env=env,text=True,timeout=180)
def install(root,bundle):
    venv.EnvBuilder(with_pip=True,system_site_packages=False).create(root)
    exe=root/"bin/python"
    run(exe,"-m","pip","install","--only-binary=:all:","--no-deps","pip==26.3")
    run(exe,INSTALLER,bundle,"--constraints",ROOT/"constraints/linux-py312.txt")
    return exe
def smoke(exe):
    result=json.loads(run(exe,LAB/"qualify_native_preview.py"))
    assert result["families"]==10 and not result["qiskit_installed"]
    assert all(r["status"]=="PASS" for r in result["identity"])
    assert result["zero_quota"]==10 and result["invalid_reference"]==2
    return result
def main():
    assert sys.platform=="linux" and sys.version_info[:2]==(3,12)
    before,after=map(lambda p:Path(p).resolve(),sys.argv[1:])
    a,aw=check(before,BASE);b,bw=check(after,CANDIDATE)
    assert a["wheels"]!=b["wheels"],"candidate must have distinct artifact identity"
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        old=install(root/"old",before);expected=smoke(old)
        new=install(root/"new",after);assert smoke(new)==expected
        corrupt=root/"corrupt";shutil.copytree(after,corrupt)
        victim=corrupt/bw[0].name
        with victim.open("ab") as f:f.write(b"tamper")
        try:check(corrupt,CANDIDATE)
        except ValueError:pass
        else:raise AssertionError("tampered bundle accepted")
        assert smoke(old)==expected
        shutil.rmtree(root/"new")
        restored=install(root/"restored",before)
        assert smoke(restored)==expected
        print(json.dumps({"status":"passed","previous":BASE,"candidate":CANDIDATE,
            "previous_wheels":a["wheels"],"candidate_wheels":b["wheels"],"families":10,
            "tampered_candidate_rejected":True,"previous_environment_preserved":True,
            "previous_reinstalled":True,"scope":"qualified canonical Linux checkpoints; not registry or exact integrated head rollback"}))
if __name__=="__main__":main()

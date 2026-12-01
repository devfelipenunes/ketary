"""Exact frozen wheel rollback on fresh environments; never publish or touch main."""
import hashlib,json,os,sys,tempfile,venv,runpy,shutil,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
LAB=ROOT/"research/qcontract_v0"
INSTALLER=LAB/"install_bundle.py"
OLD="7caf237e39a25662c992eac75496a6aa4e20931a"
NEW="3c89fb1299fbbf49541a12b6eaed21caf08b8cc3"
CORE={OLD:"9476b566953b0d2571ecda3ca238f2198f09ab4db35b8e670a07d5c66c2648eb",NEW:"5282c120dfed3e33c8d55c6f9f0bfada60c2d7892f59ce0888926f8bf9400dff"}
API="443588561a9354fb445de71781a10957f75cbb839f968db1f783f7d35c08fa84"
NATIVE={"ubuntu-22.04":"7768408b76bcc74ccff3ed8012b428ee9ea87a20e249a60a97488fd8e98f143c","macos-15":"2f3004a84b019c6714df4e513bb654779c97c030fde36ea35d944097bf57b676","windows-latest":"4ea30c770f8f1997a561c0c200e89c3f7640389e15c6187b0bc17b7373309bfa"}
def check(bundle,commit,platform):
    m,paths=runpy.run_path(str(INSTALLER))["checked_files"](bundle)
    assert m["commit"]==commit
    assert {r["sha256"] for r in m["wheels"]}=={CORE[commit],API,NATIVE[platform]}
    core=next(p for p in paths if p.name.startswith("qcontract_p02_core_local-"))
    with zipfile.ZipFile(core) as z:
        expected=hashlib.sha256(z.read("qcontract/_next_prepared.py")).hexdigest()
    return m,paths,expected
def run(exe,*args):
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1")
    return subprocess.check_output([str(exe),"-I",*map(str,args)],cwd=ROOT,env=env,text=True,timeout=240)
def install(root,bundle):
    venv.EnvBuilder(with_pip=True,system_site_packages=False).create(root)
    exe=root/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    run(exe,"-m","pip","install","--only-binary=:all:","--no-deps","pip==26.3")
    run(exe,INSTALLER,bundle,"--constraints",ROOT/"constraints/linux-py312.txt")
    return exe
def identity(exe,expected):
    actual=run(exe,"-c","import hashlib,pathlib,qcontract; p=pathlib.Path(qcontract.__file__).parent/'_next_prepared.py'; print(hashlib.sha256(p.read_bytes()).hexdigest())").strip()
    assert actual==expected
    return actual
def smoke(exe):
    r=json.loads(run(exe,LAB/"qualify_native_preview.py"))
    assert r["families"]==10 and not r["qiskit_installed"]
    assert all(x["status"]=="PASS" for x in r["identity"])
    assert r["zero_quota"]==10 and r["invalid_reference"]==2
    return r
def main():
    assert sys.version_info[:2]==(3,12)
    before,after=map(lambda p:Path(p).resolve(),sys.argv[1:3]);platform=sys.argv[3];out=Path(sys.argv[4])
    a,aw,ai=check(before,OLD,platform);b,bw,bi=check(after,NEW,platform)
    assert ai!=bi
    with tempfile.TemporaryDirectory(prefix="qc-r09-") as tmp:
        root=Path(tmp)
        old=install(root/"old",before);assert identity(old,ai)==ai;expected=smoke(old)
        new=install(root/"new",after);assert identity(new,bi)==bi;assert smoke(new)==expected
        corrupt=root/"corrupt";shutil.copytree(after,corrupt)
        victim=corrupt/next(p.name for p in bw if p.name.startswith("qcontract_p02_core_local-"))
        with victim.open("ab") as f:f.write(b"tamper")
        try:check(corrupt,NEW,platform)
        except ValueError:pass
        else:raise AssertionError("tampered candidate accepted")
        assert identity(old,ai)==ai and smoke(old)==expected
        shutil.rmtree(root/"new")
        restored=install(root/"restored",before);assert identity(restored,ai)==ai and smoke(restored)==expected
        report={"schema":"qcontract.r09-exact-rollback/v1","platform":platform,"previous":OLD,"candidate":NEW,"previous_wheels":a["wheels"],"candidate_wheels":b["wheels"],"old_installed_source_sha256":ai,"new_installed_source_sha256":bi,"families":10,"tampered_candidate_rejected":True,"previous_environment_preserved":True,"previous_reinstalled":True,"smoke":expected,"scope":"exact frozen wheel bundles, isolated clean environments; dependency index permitted; not production deployment rollback"}
        out.write_text(json.dumps(report,indent=2),encoding="utf-8");print(json.dumps({k:v for k,v in report.items() if k!="smoke"}))
if __name__=="__main__":main()

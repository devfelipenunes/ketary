"""Local optimized Alpha promotion/recovery rehearsal, no canonical runtime change."""
import hashlib,json,os,runpy,shutil,subprocess,sys,tempfile,venv,zipfile
from pathlib import Path
from quality_installed_candidates import once,REPLAY_OLD,REPLAY_NEW,JSON_OLD,JSON_NEW
from rehearse_offline_sdk import PRODUCE,RECEIVE
ROOT=Path(__file__).resolve().parents[2]
BASE="0.1.0a0";NEW="0.1.0a0+quality.unified.1"
FROZEN="1295b9465324816e3130cc95ec43dbbc24b893eccad6a34cb8fbdfa157f15dcb"
DIST="qcontract-p02-core-local"
CHANGES={"qcontract/models.py","qcontract/portable_clifford.py","qcontract/contracts.py","qcontract/authoring_pilot.py"}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args,cwd,capture=False):
    return subprocess.run([str(x) for x in args],cwd=cwd,check=True,text=True,timeout=480,
        env=dict(os.environ,SOURCE_DATE_EPOCH="1700000000"),stdout=subprocess.PIPE if capture else None).stdout
def payload(wheel):
    with zipfile.ZipFile(wheel) as z:return {n:z.read(n) for n in z.namelist() if n.startswith("qcontract/") and not n.endswith("/")}
def main():
    assert sys.version_info[:2]==(3,12)
    recover=runpy.run_path(str(ROOT/"scripts/release/rehearse_local_profile_recovery.py"))
    normalize=runpy.run_path(str(ROOT/"research/native_contract_engine/alpha/wheel_normalization.py"))["canonical_python_zip"]
    with tempfile.TemporaryDirectory(prefix="qc-promotion-") as td:
        work=Path(td);stage=work/"candidate-source"
        run([sys.executable,ROOT/"research/qcontract_v0/beta_stage_candidate.py",stage,"--variant","simplified"],work)
        (stage/"src/qcontract/experimental_beta.py").unlink()
        once(stage/"pyproject.toml",'version = "0.1.0a0+beta.2"',f'version = "{NEW}"')
        once(stage/"src/qcontract/portable_clifford.py",REPLAY_OLD,REPLAY_NEW)
        once(stage/"src/qcontract/models.py",JSON_OLD,JSON_NEW)
        for name in CHANGES:
            assert b"\r\n" not in (stage/"src"/name).read_bytes(),name
        assert b"\r\n" not in (stage/"pyproject.toml").read_bytes()
        wheels={}
        records={}
        for label,src,version in (("baseline",ROOT/"packages/qcontract-core",BASE),("unified",stage,NEW)):
            out=work/label;out.mkdir()
            run([sys.executable,"-m","pip","wheel","--no-deps","--no-build-isolation","--no-index","-w",out,src],work)
            wheel,=out.glob("*.whl")
            recover["validate_wheel"](wheel,version)
            normalize(wheel)
            records[label]=recover["validate_wheel"](wheel,version)
            wheels[label]=wheel
        # Historical normalized artifact identity is mandatory, not merely rebuilt source parity.
        assert sha(wheels["baseline"])==FROZEN,("frozen baseline hash",sha(wheels["baseline"]))
        before=payload(wheels["baseline"]);after=payload(wheels["unified"])
        assert before.keys()==after.keys()
        changed={n for n in before if before[n]!=after[n]}
        assert changed==CHANGES,changed
        recover["corrupt_control"](wheels["unified"],work/"corrupted.whl",NEW)
        env=work/"deployment";venv.EnvBuilder(with_pip=True,system_site_packages=False).create(env)
        exe=env/("Scripts/python.exe" if os.name=="nt" else "bin/python")
        def install(label,version):
            run([exe,"-I","-m","pip","--isolated","install","--no-index","--no-deps",wheels[label]],work)
            run([exe,"-I","-m","pip","--isolated","check"],work)
            result=json.loads(run([exe,"-I","-c",recover["SMOKE"],version],work,True))
            run([exe,"-I","-m","qcontract.preview_cli","--help"],work)
            return result
        def uninstall():
            run([exe,"-I","-m","pip","--isolated","uninstall","-y",DIST],work)
            run([exe,"-I","-c","import importlib.util; assert importlib.util.find_spec('qcontract') is None"],work)
        def exchange(code,dir):
            return json.loads(run([exe,"-I","-c",code,dir],work,True))
        original=work/"original";original.mkdir()
        updated=work/"updated";updated.mkdir()
        baseline=install("baseline",BASE);exchange(PRODUCE,original)
        uninstall()
        candidate=install("unified",NEW)
        forward=exchange(RECEIVE,original)
        exchange(PRODUCE,updated)
        def files(root):return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file()}
        assert files(original)==files(updated)
        run([exe,"-I",ROOT/"research/qcontract_v0/quality_signature_gate.py"],work)
        run([exe,"-I",ROOT/"research/qcontract_v0/quality_architecture_docs.py","--unified"],work)
        run([exe,"-I",ROOT/"research/qcontract_v0/quality_dx.py"],work)
        run([exe,"-I",ROOT/"research/qcontract_v0/check_installed_docs.py"],work)
        assert records["unified"]["sha256"]=="0804fe690587a3bbd13c506bc251202a8ce4677ca2f90e6ed7e81df8f6f05a26"
        uninstall()
        restored=install("baseline",BASE)
        backward=exchange(RECEIVE,updated)
        assert restored==baseline
        # Member hashes diagnose any cross-platform difference; never rewrite executable bytes in ZIP normalization.
        with zipfile.ZipFile(wheels["unified"]) as z:
            member_hashes={n:hashlib.sha256(z.read(n)).hexdigest() for n in sorted(z.namelist())}
        result={"candidate_members":member_hashes,"baseline":records["baseline"],"candidate":records["unified"],"changed_runtime_files":sorted(changed),
                "forward":forward["rows"],"backward":backward["rows"],"identical_exchange_files":files(original),
                "candidate_smoke":candidate,"rollback_smoke":restored,"corrupt_record_rejected":True,"rollback":"PASS",
                "scope":"local promotion rehearsal only, exact normalized rollback wheel; no recommendation switch or public publication"}
        (ROOT/"quality-promotion-rehearsal.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
        print(json.dumps({"rollback":"PASS","changed_runtime_files":len(changed),"exchange_files":len(files(original)),"baseline_sha256":FROZEN,"candidate_sha256":records["unified"]["sha256"]}))
if __name__=="__main__":main()

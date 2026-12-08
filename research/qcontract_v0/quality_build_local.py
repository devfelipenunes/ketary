"""Reproduce the exact normalized, internally qualified optimized core locally."""
import hashlib,runpy,shutil,sys,tempfile
from pathlib import Path
from quality_promotion_rehearsal import ROOT,NEW,CHANGES,once,REPLAY_OLD,REPLAY_NEW,JSON_OLD,JSON_NEW,run
EXPECTED="0804fe690587a3bbd13c506bc251202a8ce4677ca2f90e6ed7e81df8f6f05a26"
def main():
    if len(sys.argv)!=2:raise SystemExit("usage: quality_build_local.py OUTPUT_DIRECTORY")
    if sys.version_info[:2]!=(3,12):raise SystemExit("Python 3.12 required")
    output=Path(sys.argv[1]).resolve()
    recovery=runpy.run_path(str(ROOT/"scripts/release/rehearse_local_profile_recovery.py"))
    normalize=runpy.run_path(str(ROOT/"research/native_contract_engine/alpha/wheel_normalization.py"))["canonical_python_zip"]
    with tempfile.TemporaryDirectory(prefix="qc-local-build-") as td:
        work=Path(td);stage=work/"src"
        run([sys.executable,ROOT/"research/qcontract_v0/beta_stage_candidate.py",stage,"--variant","simplified"],work)
        (stage/"src/qcontract/experimental_beta.py").unlink()
        once(stage/"pyproject.toml",'version = "0.1.0a0+beta.2"',f'version = "{NEW}"')
        once(stage/"src/qcontract/portable_clifford.py",REPLAY_OLD,REPLAY_NEW)
        once(stage/"src/qcontract/models.py",JSON_OLD,JSON_NEW)
        for name in CHANGES:assert b"\r\n" not in (stage/"src"/name).read_bytes()
        out=work/"wheel";out.mkdir()
        run([sys.executable,"-m","pip","wheel","--no-deps","--no-build-isolation","--no-index","-w",out,stage],work)
        wheel,=out.glob("*.whl");recovery["validate_wheel"](wheel,NEW);normalize(wheel)
        record=recovery["validate_wheel"](wheel,NEW)
        if record["sha256"]!=EXPECTED:raise RuntimeError(("unexpected optimized wheel identity",record["sha256"]))
        output.mkdir(parents=True,exist_ok=True);dest=output/wheel.name
        if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest()!=EXPECTED:raise FileExistsError(dest)
        shutil.copyfile(wheel,dest)
        print(f"{EXPECTED}  {dest}")
if __name__=="__main__":main()

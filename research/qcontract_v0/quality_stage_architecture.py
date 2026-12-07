"""Requalify the existing Beta factory simplification without the Beta API."""
import argparse, json, os, pathlib, subprocess, sys, tempfile, venv
ROOT=pathlib.Path(__file__).resolve().parents[2]
def run(args,*,cwd=ROOT):
    return subprocess.check_output([str(x) for x in args],cwd=cwd,text=True,timeout=240)
def main():
    with tempfile.TemporaryDirectory(prefix="qc-architecture-") as td:
        tmp=pathlib.Path(td)
        stage=tmp/"candidate-source"
        run([sys.executable,ROOT/"research/qcontract_v0/beta_stage_candidate.py",stage,"--variant","simplified"])
        (stage/"src/qcontract/experimental_beta.py").unlink()
        meta=stage/"pyproject.toml";s=meta.read_text(encoding="utf-8")
        assert s.count('version = "0.1.0a0+beta.2"')==1
        meta.write_text(s.replace('version = "0.1.0a0+beta.2"','version = "0.1.0a0+quality.arch.1"'),encoding="utf-8")
        ledgers={};imports={}
        for profile,src in (("baseline",ROOT/"packages/qcontract-core"),("candidate",stage)):
            dest=tmp/profile;dest.mkdir()
            run([sys.executable,"-m","pip","wheel","--no-deps","--no-build-isolation","--no-index","-w",dest,src])
            wheels=list(dest.glob("*.whl"));assert len(wheels)==1
            env=dest/"venv";venv.EnvBuilder(with_pip=True).create(env)
            exe=env/("Scripts/python.exe" if os.name=="nt" else "bin/python")
            run([exe,"-I","-m","pip","--isolated","install","--no-index","--no-deps",wheels[0]],cwd=dest)
            run([exe,"-I","-m","pip","check"],cwd=dest)
            ledgers[profile]=json.loads(run([exe,"-I",ROOT/"research/qcontract_v0/beta_qualify_architecture.py"],cwd=dest))
            code="""import ast,json,inspect,qcontract
from pathlib import Path
import qcontract.contracts as c
t=ast.parse(Path(c.__file__).read_text(encoding='utf-8'))
print(json.dumps({'authoring_imports':sum(isinstance(n,ast.ImportFrom) and n.level==1 and n.module=='authoring_pilot' for n in ast.walk(t)), 'exports':{k:str(inspect.signature(getattr(qcontract,k))) for k in qcontract.__all__}}))
"""
            imports[profile]=json.loads(run([exe,"-I","-c",code],cwd=dest))
        assert ledgers["baseline"]==ledgers["candidate"]
        assert imports["baseline"]["authoring_imports"]==2 and imports["candidate"]["authoring_imports"]==0
        assert imports["baseline"]["exports"]==imports["candidate"]["exports"]
        data={"factory_cases":len(ledgers["baseline"]["rows"]),"negative_controls":len(ledgers["baseline"]["errors"]),
              "baseline_back_edges":2,"candidate_back_edges":0,"root_signatures_equal":True,
              "ledger_equal":True,"candidate_version":"0.1.0a0+quality.arch.1",
              "scope":"separate installed experimental candidate; no canonical Alpha modification; targeted compatibility not full release qualification"}
        (ROOT/"quality-architecture-candidate.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
        print(json.dumps(data))
if __name__=="__main__":main()

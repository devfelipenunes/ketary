"""Installed CLI first-use rehearsal; not a human usability study."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from qcontract_v0_preview import Circuit, ProgramIR, ContractIR

def main():
    assert sys.flags.isolated and sys.version_info[:2]==(3,12)
    assert importlib.util.find_spec("ketary") is None
    assert importlib.util.find_spec("qiskit") is None
    assert importlib.util.find_spec("qcontract") is None
    cli=Path(sys.executable).parent/("qcontract-preview.exe" if sys.platform=="win32" else "qcontract-preview")
    assert cli.is_file(),cli
    start=time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        rows=[]
        def call(*args,expected=0,json_result=True):
            p=subprocess.run([str(cli),*map(str,args)],cwd=root,capture_output=True,text=True,timeout=30)
            assert p.returncode==expected,(args,p.returncode,p.stderr)
            rows.append({"command":args[0],"exit":p.returncode})
            return json.loads(p.stdout) if json_result else p
        caps=call("describe")
        assert caps["schema"]=="qcontract.preview.capabilities/v1" and caps["native"] is False
        call("init","bell",json_result=False)
        program=root/"bell/program.json";intent=root/"bell/contract.json"
        original=intent.read_bytes()
        plan=ContractIR.from_json(original)
        p=ProgramIR.from_json(program.read_bytes())
        assert call("check",program,intent)["contract"]==plan.digest
        report=call("verify",program,intent)
        assert report["program"]==p.digest and report["contract"]==plan.digest
        assert [r["status"] for r in report["results"]]==["PASS","PASS"]
        (root/"report.json").write_text(json.dumps(report),encoding="utf-8")
        assert call("explain",program,intent)==report
        exported=ProgramIR.from_json(json.dumps(call("export",program,intent)).encode())
        assert exported.digest==p.digest
        counts=call("run",program,intent,"--shots",32,"--seed",7)["counts"]
        assert set(counts)<={"00","11"} and sum(counts.values())==32
        mutant=root/"mutant.json"
        mutant.write_bytes(Circuit(2).h(0).cx(0,1).z(0).snapshot().to_json())
        assert [r["status"] for r in call("verify",mutant,intent,expected=1)["results"]]==["FAIL","PASS"]
        assert all(r["status"]=="INCONCLUSIVE" for r in call("verify",program,intent,"--max-work",1,expected=1)["results"])
        mutant.write_bytes(Circuit(2).t(0).snapshot().to_json())
        assert all(r["status"]=="UNSUPPORTED" for r in call("verify",mutant,intent,expected=1)["results"])
        mutant.write_bytes(b'{"schema":"invalid"}')
        call("check",mutant,intent,expected=2,json_result=False)
        assert intent.read_bytes()==original
        assert json.loads((root/"report.json").read_text())==report
        print(json.dumps({"status":"passed","commands":rows,"elapsed_seconds":time.monotonic()-start,
            "scope":"automated installed CLI first-use rehearsal; excludes download/install and human timing"}))

if __name__=="__main__":main()

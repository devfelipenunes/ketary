"""Real independent Python processes, installed core, no native dependency.

An automated transfer rehearsal is not human feedback or authenticity.
"""
import json
import subprocess
import sys
from pathlib import Path
import pytest
from qcontract import Circuit,ContractIR,transition
from qcontract.domains import NamedDomain,Equivalent,Reference
from qcontract.models import canonical
from qcontract.sdk_session import SDKSession

CHECKER=r"""
import json,sys
from pathlib import Path
from qcontract import ProgramIR,ContractIR
from qcontract.compact_evidence import check_compact
from qcontract.specialized_evidence import check_specialized
root=Path(sys.argv[1]); mode=sys.argv[2]
program=ProgramIR.from_json((root/'program.json').read_bytes())
intent=ContractIR.from_json((root/'intent.json').read_bytes())
refs={}
for p in sorted(root.glob('reference-*.json')):
    r=ProgramIR.from_json(p.read_bytes());refs[r.digest]=r
raw=(root/'evidence.json').read_bytes()
if mode=='compact':
    result=check_compact(program,intent,raw)
else:
    result=check_specialized(program,intent,raw,references=refs)
print(json.dumps({"status":result.status,"verdicts":result.verdicts}))
sys.exit(0 if result.status=="valid" else 2)
"""

@pytest.mark.parametrize("mode",["compact","mixed"])
def test_transfer_rehearsal(tmp_path,mode):
    refs={}
    if mode=="compact":
        p=Circuit(2).h(0).cx(0,1).snapshot()
        intent=ContractIR.states(2,xx="XX",zz="ZZ")
        mutant=Circuit(2).h(0).cx(0,1).z(0).snapshot()
    else:
        p=Circuit(2).t(0).t(0).snapshot();ref=Circuit(2).s(0).snapshot()
        intent=ContractIR(2,(transition("z",before="IZ",after="IZ"),NamedDomain("eq",Equivalent(Reference(2,ref.digest)))))
        refs={ref.digest:ref}
        mutant=Circuit(2).t(0).snapshot()
    report=SDKSession().verify(p,intent,portable=True,references=refs).require(portable=True)
    (tmp_path/"program.json").write_bytes(p.to_json())
    (tmp_path/"intent.json").write_bytes(intent.to_json())
    (tmp_path/"evidence.json").write_bytes(report.evidence)
    for i,r in enumerate(refs.values()):(tmp_path/f"reference-{i}.json").write_bytes(r.to_json())
    def replay():
        return subprocess.run([sys.executable,"-I","-c",CHECKER,str(tmp_path),mode],capture_output=True,text=True,timeout=30,check=False)
    result=replay()
    assert result.returncode==0,result.stderr
    assert json.loads(result.stdout)=={"status":"valid","verdicts":["PASS","PASS"]}
    (tmp_path/"program.json").write_bytes(mutant.to_json())
    result=replay()
    assert result.returncode==2 and json.loads(result.stdout)["status"]=="invalid",result.stderr
    (tmp_path/"program.json").write_bytes(p.to_json())
    obj=json.loads(report.evidence);obj["rows"][0]["verdict"]="FAIL"
    (tmp_path/"evidence.json").write_bytes(canonical(obj))
    result=replay()
    assert result.returncode==2 and json.loads(result.stdout)["status"]=="invalid",result.stderr
    (tmp_path/"evidence.json").write_bytes(report.evidence)
    assert replay().returncode==0

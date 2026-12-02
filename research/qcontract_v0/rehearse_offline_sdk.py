"""Rehearse a dependency-free handoff across two clean installed environments.

No package index is used for installation. Hashes identify the actual
wheel but do not authenticate its publisher. No external users involved.
"""
import hashlib,json,os,shutil,subprocess,sys,tempfile,venv
from pathlib import Path

PRODUCE=r'''
import importlib.util,json,sys
from pathlib import Path
from qcontract import Circuit,ContractIR,transition,ExecutionPolicy
from qcontract.domains import NamedDomain,Equivalent,Reference
from qcontract.sdk_workflow import bind
import qcontract
assert sys.flags.isolated
assert Path(qcontract.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
for name in ("qiskit","numpy","torch","ketary"):
    assert importlib.util.find_spec(name) is None,name
root=Path(sys.argv[1])
p=Circuit(2).h(0).cx(0,1).snapshot()
plan=ContractIR.states(2,xx="XX",zz="ZZ")
w=bind(plan)
report,result,usage=w.run(p,execution_policy=ExecutionPolicy(backend="dense"))
assert abs(result.probabilities()[0]-.5)<1e-10
cases=[("compact",p,plan,{},report.evidence)]
p=Circuit(2).t(0).t(0).snapshot();ref=Circuit(2).s(0).snapshot()
plan=ContractIR(2,(transition("z",before="IZ",after="IZ"),NamedDomain("eq",Equivalent(Reference(2,ref.digest)))))
refs={ref.digest:ref};w=bind(plan,references=refs)
report=w.verify(p).require(portable=True)
cases.append(("mixed",p,plan,refs,report.evidence))
for name,p,plan,refs,raw in cases:
    dest=root/name;dest.mkdir()
    (dest/"program.json").write_bytes(p.to_json())
    (dest/"contract.json").write_bytes(plan.to_json())
    (dest/"evidence.json").write_bytes(raw)
    for key,r in refs.items():(dest/(key+".reference.json")).write_bytes(r.to_json())
print(json.dumps({"produced":len(cases),"package":str(Path(qcontract.__file__).resolve())}))
'''
RECEIVE=r'''
import importlib.util,json,sys
from pathlib import Path
from qcontract import ProgramIR,ContractIR,Circuit
from qcontract.models import canonical
from qcontract.sdk_workflow import replay_evidence
import qcontract
assert sys.flags.isolated
assert Path(qcontract.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
for name in ("qiskit","numpy","torch","ketary"):
    assert importlib.util.find_spec(name) is None,name
root=Path(sys.argv[1]);rows=[]
for name in ("compact","mixed"):
    dest=root/name
    p=ProgramIR.from_json((dest/"program.json").read_bytes())
    plan=ContractIR.from_json((dest/"contract.json").read_bytes())
    refs={}
    for f in dest.glob("*.reference.json"):
        r=ProgramIR.from_json(f.read_bytes());refs[r.digest]=r
    raw=(dest/"evidence.json").read_bytes()
    r=replay_evidence(p,plan,raw,references=refs)
    assert r.established and r.verdicts==("PASS","PASS")
    obj=json.loads(raw);obj["rows"][0]["verdict"]="FAIL"
    assert replay_evidence(p,plan,canonical(obj),references=refs).status=="invalid"
    mutant=p.then(Circuit(p.width).z(0).snapshot())
    assert replay_evidence(mutant,plan,raw,references=refs).status=="invalid"
    assert replay_evidence(p,plan,raw,references=refs,max_work=1).status=="exhausted"
    rows.append({"case":name,"evidence_bytes":len(raw),"controls":4})
print(json.dumps({"rows":rows,"package":str(Path(qcontract.__file__).resolve())}))
'''
def run(args,cwd):
    return subprocess.check_output([str(x) for x in args],cwd=cwd,text=True,timeout=120)
def main():
    wheels=list(Path(sys.argv[1]).resolve().glob("*.whl"))
    if len(wheels)!=1:raise ValueError("exactly one core wheel required")
    source=wheels[0];digest=hashlib.sha256(source.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory(prefix="qc offline ") as tmp:
        root=Path(tmp);exchange=root/"exchange";exchange.mkdir()
        wheel=root/source.name;shutil.copyfile(source,wheel)
        assert hashlib.sha256(wheel.read_bytes()).hexdigest()==digest
        results=[]
        for label,code in (("producer",PRODUCE),("receiver",RECEIVE)):
            dest=root/label
            venv.EnvBuilder(with_pip=True,system_site_packages=False).create(dest)
            exe=dest/("Scripts/python.exe" if os.name=="nt" else "bin/python")
            run([exe,"-I","-m","pip","--isolated","install","--no-index","--no-deps",wheel],root)
            run([exe,"-I","-m","pip","--isolated","check"],root)
            info=json.loads(run([exe,"-I","-c",code,exchange],root));info["environment"]=label
            results.append(info)
        assert results[0]["package"]!=results[1]["package"]
    print(json.dumps({"schema":"qcontract.offline-handoff/v1","wheel":source.name,"sha256":digest,"python":sys.version,"environments":results},indent=2))
if __name__=="__main__":main()

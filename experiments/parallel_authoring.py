"""Five standalone teaching projects + deterministic repair harness, not agent trials."""
import json,sys,subprocess,textwrap,hashlib
from pathlib import Path
from qcontract import Circuit,Observable,ContractIR,state_eigen,verify
from qcontract.portable_report import make_report,check_report
TEMPLATE='''from pathlib import Path
from qcontract import Circuit, Observable, ContractIR, state_eigen, verify, compile_checked, run_checked
from qcontract.portable_report import make_report, check_report

def main():
    w = {width}
    plan = ContractIR(w, (state_eigen("required", observable=Observable.from_label({label})),))
    circuit = Circuit(w)
{build}
    good = circuit.snapshot()
    assert verify(good, plan)[0].status == "PASS"
    report = make_report(good, plan)
    assert check_report(good, plan, report).status == "valid"
    result = run_checked(compile_checked(good, plan), plan)
    assert abs(result.expectation(Observable.from_label({label}))-1)<1e-9
    circuit.{mutant}({wire})
    bad = circuit.snapshot()
    assert verify(bad, plan)[0].status == "FAIL"
    try: compile_checked(bad, plan)
    except ValueError: pass
    else: raise AssertionError("mutation accepted")
    Path("contract.json").write_bytes(plan.to_json())
    Path("program.json").write_bytes(good.to_json())
    Path("evidence.json").write_bytes(report)
    print("PASS")

if __name__ == "__main__": main()
'''
SPECS=[
 ("bell",2,"XX",["circuit.h(0).cx(0,1)"],"z",0),
 ("ghz",3,"XXX",["circuit.h(0).cx(0,1).cx(0,2)"],"z",0),
 ("graph",3,"ZXZ",["circuit.h(0).h(1).h(2)","circuit.h(1).cx(0,1).h(1)","circuit.h(2).cx(1,2).h(2)"],"z",1),
 ("uncompute",3,"IZI",["circuit.cx(0,1).cx(1,2).cx(1,2).cx(0,1)"],"x",1),
 ("phase",2,"IY",["circuit.h(0).s(0)"],"z",0)]
def main(out):
    root=Path(out);root.mkdir(exist_ok=True);rows=[];repairs=[]
    for name,w,label,build,mutant,wire in SPECS:
        d=root/name;d.mkdir(exist_ok=True)
        source=TEMPLATE.format(width=w,label=repr(label),build=textwrap.indent("\n".join(build),"    "),mutant=mutant,wire=wire)
        (d/"main.py").write_text(source);(d/"README.md").write_text(f"# {name}\nPython 3.12 and the exact reviewed core wheel. Run python -I main.py. Frozen observable {label}. No hardware.\n")
        p=subprocess.run([sys.executable,"-I","main.py"],cwd=d,text=True,capture_output=True,timeout=30)
        rows.append({"project":name,"passed":p.returncode==0,"source_sha256":hashlib.sha256(source.encode()).hexdigest(),"lines":len(source.splitlines()),"stdout":p.stdout,"stderr":p.stderr})
    # No model API: a deterministic bounded search over candidate edits.
    for i in range(30):
        w=2+i%5;c=Circuit(w).h(0)
        for k in range(1,w):c.cx(0,k)
        c.z(i%w);bad=c.snapshot()
        plan=ContractIR(w,(state_eigen("required",observable=Observable.from_label("X"*w)),))
        assert verify(bad,plan)[0].status=="FAIL"
        attempts=0;accepted=None
        for k in range(w):
            attempts+=1;candidate=Circuit(w).extend(bad,wires=tuple(range(w))).z(k).snapshot()
            if verify(candidate,plan)[0].status=="PASS":
                raw=make_report(candidate,plan)
                if check_report(candidate,plan,raw).status=="valid":
                    accepted=candidate.digest;break
        repairs.append({"id":i,"attempts":attempts,"accepted":accepted,"passed":accepted is not None})
    report={"schema":"qcontract.parallel-authoring/v1","fronts":["F10","F11","F12"],"projects":rows,"scripted_repairs":repairs,"autonomous_agent_runs":0,"scope":"five standalone programs; deterministic repair search, not model agents; source metrics only"}
    (root/"summary.json").write_text(json.dumps(report));print(json.dumps(report))
    assert all(r["passed"] for r in rows+repairs)
if __name__=="__main__":main(sys.argv[1])

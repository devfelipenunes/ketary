"""35 authored internal executable scenarios, not independent humans or agents."""
import argparse,hashlib,json,os,random,subprocess,sys,time,traceback
from pathlib import Path

# Each block has a satisfying implementation, a specific defect, and an
# equivalent alternative containing a redundant self-inverse gate pair.
BLOCKS=[
 ("bell-xx",2,"state",None,"XX",[("h",0),("cx",0,1)],[("h",0),("cx",0,1),("z",0)]),
 ("ghz-xxx",3,"state",None,"XXX",[("h",0),("cx",0,1),("cx",1,2)],[("h",0),("cx",0,1),("cx",1,2),("z",2)]),
 ("signed-z",1,"state",None,"-Z",[("x",0)],[]),
 ("wire-order",2,"state",None,"ZI",[("x",0)],[("x",0),("x",1)]),
 ("plus-x",1,"state",None,"X",[("h",0)],[("h",0),("z",0)]),
 ("hadamard",1,"transition","Z","X",[("h",0)],[]),
 ("phase",1,"transition","X","Y",[("s",0)],[]),
 ("cx-x",2,"transition","IX","XX",[("cx",0,1)],[]),
 ("cx-z",2,"transition","ZZ","ZI",[("cx",0,1)],[]),
 ("signed-transition",1,"transition","-Z","Z",[("x",0)],[]),
]
EXPECTED=["PASS","FAIL","PASS"]
def sha(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def plan(w,kind,before,after):
    from qcontract import Observable,ContractIR,transition,state_eigen
    after=Observable.from_label(after)
    claim=state_eigen("required",observable=after) if kind=="state" else transition("required",before=Observable.from_label(before),after=after)
    return ContractIR(w,(claim,))
def qc(w,ops):
    from qcontract import Circuit
    c=Circuit(w)
    for g,*wires in ops:getattr(c,g)(*wires)
    return c.snapshot()
def pauli(label):
    from qiskit.quantum_info import Pauli
    return (-1 if label.startswith("-") else 1)*Pauli(label.lstrip("-")).to_matrix()
def numerical(w,kind,before,after,ops):
    import numpy as np
    from qiskit import QuantumCircuit
    from qiskit.quantum_info import Statevector,Operator
    c=QuantumCircuit(w)
    for g,*wires in ops:getattr(c,g)(*wires)
    b=pauli(after)
    if kind=="state":
        v=Statevector.from_instruction(c).data
        ok=np.linalg.norm(b@v-v)<=1e-10
    else:
        u=Operator(c).data
        ok=np.linalg.norm(u.conj().T@b@u-pauli(before))<=1e-10
    return "PASS" if ok else "FAIL"
def block(index,arm):
    from qcontract import verify
    name,w,kind,before,after,good,bad=BLOCKS[index]
    variants=[good,bad,good+[("x",0),("x",0)]]
    rows=[]; evidence=[]
    if arm=="C":
        p=plan(w,kind,before,after)
        frozen=p.digest
    for ops in variants:
        if arm=="A":
            status=numerical(w,kind,before,after,ops)
        else:
            program=qc(w,ops)
            if arm=="B":p=plan(w,kind,before,after)
            status=verify(program,p)[0].status
            if arm=="C":
                from qcontract.portable_report import make_report,check_report
                assert p.digest==frozen
                raw=make_report(program,p)
                checked=check_report(program,p,raw)
                assert checked.status=="valid",checked.status
                evidence.append(hashlib.sha256(raw).hexdigest())
        rows.append(status)
    return {"task":name,"arm":arm,"observed":rows,"expected":EXPECTED,
            "passed":rows==EXPECTED,"controls":len(rows),"evidence_sha256":evidence,
            "scope":"A numerical; B implementation-first exact check; C contract-first exact check plus independent replay"}
def developer(i):
    from qcontract import Circuit,Observable,ContractIR,state_eigen,verify,compile_checked,run_checked
    from qcontract.portable_report import make_report,check_report
    import importlib.util
    names=["first-use","wire-order","signed-phase","checked-rewrite","limits-and-ci"]
    results=[]
    if i==0:
        p=Circuit(2).h(0).cx(0,1).snapshot()
        c=plan(2,"state",None,"XX")
        results=[verify(p,c)[0].status=="PASS",
                 verify(Circuit(2).h(0).cx(0,1).z(0).snapshot(),c)[0].status=="FAIL",
                 type(p).__module__.startswith("qcontract."),
                 importlib.util.find_spec("qcontract_v0_preview") is None]
    elif i==1:
        p=qc(2,[("x",0)])
        results=[verify(p,plan(2,"state",None,"ZI"))[0].status=="PASS",
                 verify(p,plan(2,"state",None,"IZ"))[0].status=="FAIL",
                 verify(p,plan(2,"state",None,"-IZ"))[0].status=="PASS"]
    elif i==2:
        p=qc(2,[("h",0),("cx",0,1)])
        bad=qc(2,[("h",0),("cx",0,1),("z",0)])
        c=plan(2,"state",None,"XX")
        results=[verify(p,c)[0].status=="PASS",verify(bad,c)[0].status=="FAIL",
                 verify(bad,plan(2,"state",None,"ZZ"))[0].status=="PASS",
                 check_report(bad,c,make_report(bad,c)).status=="valid"]
    elif i==3:
        p=qc(1,[("h",0),("x",0),("x",0)])
        c=plan(1,"state",None,"X")
        a=compile_checked(p,c)
        run_checked(a,c)
        results=[a.contract_digest==c.digest,verify(a.program,c)[0].status=="PASS",
                 len(a.program.operations)<len(p.operations)]
        try:run_checked(a,plan(1,"state",None,"Z"))
        except ValueError:results.append(True)
        else:results.append(False)
    else:
        p=qc(2,[("h",0),("cx",0,1)])
        c=plan(2,"state",None,"XX")
        raw=make_report(p,c)
        results=[verify(p,c,max_work=1)[0].status=="INCONCLUSIVE",
                 verify(qc(2,[("t",0)]),c)[0].status=="UNSUPPORTED",
                 check_report(p,c,raw+b" ").status=="invalid"]
        try:compile_checked(p,c,max_work=1)
        except ValueError:results.append(True)
        else:results.append(False)
    return {"task":names[i],"arm":"D","observed":results,"passed":all(results),
            "controls":len(results),"scope":"authored scripted developer persona, not human usability"}
def main():
    a=argparse.ArgumentParser();a.add_argument("--single");a.add_argument("--output",type=Path)
    args=a.parse_args()
    if args.single:
        kind,i,arm=args.single.split(":")
        print(json.dumps(developer(int(i)) if kind=="D" else block(int(i),arm)))
        return
    slots=[("D",i,"D") for i in range(5)]
    rng=random.Random(666)
    for i in range(10):
        arms=list("ABC");rng.shuffle(arms)
        slots.extend(("B",i,arm) for arm in arms)
    rows=[]
    for kind,i,arm in slots:
        started=time.perf_counter_ns()
        try:
            p=subprocess.run([sys.executable,"-I",str(Path(__file__).resolve()),"--single",f"{kind}:{i}:{arm}"],capture_output=True,text=True,timeout=60)
            if p.returncode:row={"passed":False,"error":p.stderr[-4000:],"controls":0}
            else:row=json.loads(p.stdout)
        except subprocess.TimeoutExpired:row={"passed":False,"error":"timeout","controls":0}
        row.update(id=f"D{i+1:02d}" if kind=="D" else f"B{i+1:02d}-{arm}",arm=arm,
                   elapsed_ms=(time.perf_counter_ns()-started)/1e6)
        rows.append(row)
        print(json.dumps(row),flush=True)
    from importlib.metadata import version
    report={"schema":"qcontract.internal-authored-trials/v1","candidate":"7caf237e39a25662c992eac75496a6aa4e20931a",
            "source_main":"b32ab6429af8c4a277a99dcb58422c45290c4b73",
            "python":sys.version,"qiskit":version("qiskit"),"task_bank_sha256":sha(BLOCKS),
            "planned":35,"executed":len(rows),"passed":sum(r["passed"] for r in rows),
            "actual_independent_developers":0,"actual_independent_agent_trials":0,
            "scope":"single author, scripted tests, no independent humans or autonomous model calls; elapsed includes subprocess/import overhead; no performance superiority or usability claim",
            "arms":{arm:{"executed":sum(r["arm"]==arm for r in rows),"passed":sum(r["arm"]==arm and r["passed"] for r in rows)} for arm in "DABC"},
            "rows":rows}
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    assert len(rows)==35 and len({r["id"] for r in rows})==35
    assert report["passed"]==35, "one or more trials failed"
if __name__=="__main__":main()

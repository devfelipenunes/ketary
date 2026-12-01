"""Thirty scoped DX tasks: 20 matched mathematical tasks, 10 operational controls.

The first five historical tasks remain separately frozen. This corpus has
intentional overlap (Bell/GHZ/CNOT) and is not an independent human trial.
Expected clean properties are authored analytically; Stim verifies all
variants independently of QContract, with Qiskit as a matched comparator.
"""
import json, runpy, sys
from pathlib import Path
import qcontract as q
from qiskit import QuantumCircuit
from qcontract.qiskit_adapter import from_qiskit,to_qiskit

def g(name,*wires):return (name,wires)
def task(category,name,n,kind,spec,ops,split=None):
    return dict(category=category,task=name,width=n,kind=kind,requirements=spec,operations=ops,split=split)
def T(cat,name,n,spec,ops,split=None):return task(cat,name,n,"transition",spec,ops,split)
def S(cat,name,n,spec,ops,split=None):return task(cat,name,n,"state",spec,ops,split)
TASKS=[
 S("basic","basis-one",1,("-Z",),[g("x",0)]),
 S("basic","plus",1,("X",),[g("h",0)]),
 S("basic","phase-plus",1,("Y",),[g("h",0),g("s",0)]),
 S("basic","bell",2,("XX","ZZ"),[g("h",0),g("cx",0,1)]),
 S("basic","ghz-four",4,("XXXX","IIZZ","IZIZ","ZIIZ"),[g("h",0)]+[g("cx",0,i) for i in (1,2,3)]),
 S("algorithm","deutsch-balanced",2,("-IZ","-XI"),[g("x",1),g("h",1),g("h",0),g("cx",0,1),g("h",0)]),
 S("algorithm","bv-mask-101",4,("-IIIZ","IIZI","-IZII","-XIII"),[g("x",3),g("h",3)]+[g("h",i) for i in range(3)]+[g("cx",i,3) for i in (0,2)]+[g("h",i) for i in range(3)]),
 T("algorithm","parity-accumulator",3,(("ZZZ","ZII"),),[g("cx",0,2),g("cx",1,2)]),
 T("algorithm","repetition-encoder",3,(("IIX","XXX"),("IIZ","IIZ")),[g("cx",0,1),g("cx",0,2)]),
 S("algorithm","two-node-graph",2,("ZX","XZ"),[g("h",0),g("h",1),g("h",1),g("cx",0,1),g("h",1)]),
 T("verification","hadamard-conjugation",1,(("Z","X"),("X","Z")),[g("h",0)]),
 T("verification","phase-conjugation",1,(("X","Y"),("Z","Z")),[g("s",0)]),
 T("verification","cnot-control",2,(("IX","XX"),),[g("cx",0,1)]),
 T("verification","cnot-target",2,(("ZI","ZZ"),),[g("cx",0,1)]),
 T("verification","signed-reflection",1,(("Z","-Z"),),[g("x",0)]),
 T("composition","hadamard-pair",1,(("X","X"),("Z","Z")),[g("h",0),g("h",0)],1),
 T("composition","phase-inverse",1,(("X","X"),("Z","Z")),[g("s",0),g("sdg",0)],1),
 T("composition","cnot-inverse",2,(("IX","IX"),("ZI","ZI")),[g("cx",0,1),g("cx",0,1)],1),
 T("composition","module-inverse",2,(("IX","IX"),("IZ","IZ"),("XI","XI"),("ZI","ZI")),[g("h",0),g("s",1),g("cx",0,1),g("cx",0,1),g("sdg",1),g("h",0)],3),
 S("composition","ordered-phase",1,("Y",),[g("h",0),g("s",0)],1),
]
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def mutate(row):
    label=row["requirements"][0] if row["kind"]=="state" else row["requirements"][0][1]
    axes=label.lstrip("-")
    for i,axis in enumerate(reversed(axes)):
        if axis!="I":
            return g("z" if axis=="X" else "x",i)
    raise RuntimeError("identity-only fixture")
def composed_sources(ns,row):
    src=ns["sources"](row["width"],row["kind"],row["requirements"])
    # Actual composition, not just a flattened circuit construction.
    if row["split"] is not None:
        n=row["width"];split=row["split"]
        src["qcontract"]=src["qcontract"].replace(
            f"    circuit = Circuit({n})\n    for gate,wires in ops:\n        circuit.append(gate,*wires)\n    program = circuit.snapshot()",
            f"    left, right = Circuit({n}), Circuit({n})\n    for gate,wires in ops[:{split}]:\n        left.append(gate,*wires)\n    for gate,wires in ops[{split}:]:\n        right.append(gate,*wires)\n    program = left.snapshot().then(right.snapshot())")
        src["qiskit"]=src["qiskit"].replace(
            f"    circuit = QuantumCircuit({n})\n    for gate,wires in ops:\n        getattr(circuit,gate)(*wires)",
            f"    left, right = QuantumCircuit({n}), QuantumCircuit({n})\n    for gate,wires in ops[:{split}]:\n        getattr(left,gate)(*wires)\n    for gate,wires in ops[{split}:]:\n        getattr(right,gate)(*wires)\n    circuit = left.compose(right)")
        need("left.snapshot().then" in src["qcontract"] and "left.compose" in src["qiskit"],"composition template changed")
    return src

def matched(ns,out):
    rows=[]
    for row in TASKS:
        src=composed_sources(ns,row)
        funcs={}
        for arm,code in src.items():
            folder=out/"solutions"/row["category"]/row["task"];folder.mkdir(parents=True,exist_ok=True)
            (folder/(arm+".py")).write_text(code,encoding="utf-8")
            space={};exec(compile(code,arm+".py","exec"),space);funcs[arm]=space["evaluate"]
        base=row["operations"];n=row["width"];spec=row["requirements"];kind=row["kind"]
        cases=[]
        for variant,ops in (("correct",base),("defect",base+[mutate(row)]),("equivalent",base+[g("h",0),g("h",0)])):
            expected=ns["independent"](n,kind,spec,ops)
            need(all(v=="PASS" for v in expected) if variant!="defect" else expected[0]=="FAIL",row["task"]+" invalid analytical fixture")
            got={arm:fn(ops) for arm,fn in funcs.items()}
            need(all(x==expected for x in got.values()),row["task"]+"/"+variant+" verdict mismatch")
            cases.append(dict(variant=variant,operations=ops,expected=expected,verdicts=got))
        rows.append({**row,"source_metrics":{k:ns["count"](v) for k,v in src.items()},"cases":cases})
    return rows

def operational():
    p=q.Circuit(2).h(0).cx(0,1).snapshot()
    plan=q.ContractIR(2,(q.state_eigen("XX",observable="XX"),))
    rows=[]
    def status(name,program,expected,**kw):
        r=q.verify(program,plan,**kw)[0]
        need(r.status==expected,name);rows.append(dict(category="diagnosis",task=name,status=r.status,route=r.route))
    def reject(category,name,fn):
        try:fn()
        except (TypeError,ValueError,RuntimeError) as exc:
            rows.append(dict(category=category,task=name,status="REJECTED",exception=type(exc).__name__,message=str(exc)))
        else:raise RuntimeError("accepted invalid "+name)
    status("phase-defect",q.Circuit.from_program(p).z(0).snapshot(),"FAIL")
    status("quota",p,"INCONCLUSIVE",max_work=1)
    status("unsupported-core",q.Circuit(2).t(0).snapshot(),"UNSUPPORTED")
    reject("diagnosis","width-mismatch",lambda:q.verify(q.Circuit(1).snapshot(),plan))
    reject("diagnosis","duplicate-name",lambda:q.ContractIR(2,(plan.claims[0],)*2))
    back=from_qiskit(to_qiskit(p));need(back==p and back.digest==p.digest,"migration round trip")
    rows.append(dict(category="migration",task="static-roundtrip",status="PASS",digest=back.digest))
    measured=QuantumCircuit(2,2);measured.measure(0,0)
    reset=QuantumCircuit(2);reset.reset(0)
    phase=QuantumCircuit(2);phase.global_phase=0.125
    custom=QuantumCircuit(1);custom.rx(0.1,0)
    for name,c in (("measurement",measured),("reset",reset),("global-phase",phase),("unsupported-rotation",custom)):
        reject("migration",name,lambda c=c:from_qiskit(c))
    return rows

def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    ns=runpy.run_path(str(Path(__file__).with_name("dx_calibration_v0.py")))
    rows=matched(ns,out);extra=operational()
    categories={cat:sum(r["category"]==cat for r in rows+extra) for cat in ("basic","algorithm","verification","composition","diagnosis","migration")}
    need(set(categories.values())=={5},"category counts")
    report=dict(schema="qcontract.dx-expanded-calibration/v1",scope="20 matched authored Clifford tasks and 10 QContract-only operational controls; not human productivity, formal proof parity, full algorithm coverage or performance ranking",categories=categories,matched=rows,operational=extra)
    (out/"results.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(dict(categories=categories,matched_cases=sum(len(r["cases"]) for r in rows),claims_per_arm=sum(len(c["expected"]) for r in rows for c in r["cases"]),operational=len(extra),tokens={arm:sum(r["source_metrics"][arm]["tokens"] for r in rows) for arm in ("qcontract","qiskit")})))
if __name__=="__main__":main()

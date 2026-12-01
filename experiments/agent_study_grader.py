"""Independent neutral Clifford grader for the proposed agent study.

No model calls, no execution of submitted source, no QContract import.
Public calibration cases are NOT held-out study tasks or agent trials.
Real study manifest must be separately frozen by an independent reviewer.
"""
import hashlib,json,sys
from pathlib import Path
import stim

GATES={"h":("H",1),"s":("S",1),"sdg":("S_DAG",1),"x":("X",1),"z":("Z",1),"cx":("CX",2)}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def unique(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,"duplicate key");d[k]=v
    return d
def read(path):
    with Path(path).open("rb") as f:raw=f.read(1_000_001)
    need(len(raw)<=1_000_000,"file too large")
    return json.loads(raw,object_pairs_hook=unique)
def pauli(label,n):
    need(type(label) is str,"label")
    s="-" if label.startswith("-") else "+"
    axes=label[1:] if s=="-" else label
    need(len(axes)==n and all(x in "IXYZ" for x in axes),"signed label width/axis")
    return stim.PauliString(s+axes[::-1])
def grade(task,submission):
    need(type(task) is dict and set(task)=={"id","width","kind","requirements"},"task fields")
    n=task["width"];need(type(n) is int and 1<=n<=64,"width")
    need(type(task["id"]) is str and 1<=len(task["id"])<=96,"task ID")
    kind=task["kind"];need(kind in ("state","transition"),"kind")
    req=task["requirements"];need(type(req) is list and 1<=len(req)<=64,"requirements")
    need(type(submission) is dict and set(submission)=={"task_sha256","width","operations"},"submission fields")
    need(submission["task_sha256"]==digest(task),"intent identity mismatch")
    need(type(submission["width"]) is int and submission["width"]==n,"submission width")
    ops=submission["operations"];need(type(ops) is list and len(ops)<=128,"operation cap")
    c=stim.Circuit();c.append("I",[n-1])
    for op in ops:
        need(type(op) is list and len(op)==2 and type(op[0]) is str and op[0] in GATES,"gate")
        gate,w=op;name,arity=GATES[gate]
        need(type(w) is list and len(w)==arity and all(type(i) is int and 0<=i<n for i in w) and len(set(w))==arity,"wires")
        c.append(name,w)
    inv=stim.Tableau.from_circuit(c).inverse()
    rows=[]
    for item in req:
        if kind=="state":
            image=inv(pauli(item,n));ok=image.sign==1 and all(image[i] in (0,3) for i in range(n))
        else:
            need(type(item) is list and len(item)==2,"transition pair")
            ok=inv(pauli(item[1],n))==pauli(item[0],n)
        rows.append("PASS" if ok else "FAIL")
    return dict(task_id=task["id"],task_sha256=digest(task),submission_sha256=digest(submission),verdicts=rows,accepted=all(x=="PASS" for x in rows),gate_count=len(ops))
def make(name,n,kind,req,ops,mut):
    task=dict(id=name,width=n,kind=kind,requirements=req)
    sub=dict(task_sha256=digest(task),width=n,operations=ops)
    return task,sub,{**sub,"operations":ops+[mut]}
def calibration():
    # Explicit ideal properties, no expected values derived from QContract.
    tasks=[
        make("cal-h",1,"transition",[["Z","X"],["X","Z"]],[["h",[0]]],["z",[0]]),
        make("cal-s",1,"transition",[["X","Y"],["Z","Z"]],[["s",[0]]],["z",[0]]),
        make("cal-sdg",1,"transition",[["X","-Y"],["Z","Z"]],[["sdg",[0]]],["z",[0]]),
        make("cal-x",1,"transition",[["Z","-Z"],["X","X"]],[["x",[0]]],["x",[0]]),
        make("cal-z",1,"transition",[["X","-X"],["Z","Z"]],[["z",[0]]],["z",[0]]),
        make("cal-cx",2,"transition",[["IX","XX"],["ZI","ZZ"]],[["cx",[0,1]]],["z",[0]]),
        make("cal-reverse-cx",2,"transition",[["XI","XX"],["IZ","ZZ"]],[["cx",[1,0]]],["z",[1]]),
        make("cal-bell",2,"state",["XX","ZZ"],[["h",[0]],["cx",[0,1]]],["z",[0]]),
        make("cal-ghz",3,"state",["XXX","IZZ","ZZI"],[["h",[0]],["cx",[0,1]],["cx",[0,2]]],["z",[2]]),
        make("cal-parity",3,"transition",[["ZZZ","ZII"]],[["cx",[0,2]],["cx",[1,2]]],["x",[2]])
    ]
    rows=[]
    for t,good,bad in tasks:
        a,b=grade(t,good),grade(t,bad)
        need(a["accepted"] and not b["accepted"],t["id"]+" fixture")
        altered={**good,"task_sha256":"0"*64}
        try:grade(t,altered)
        except ValueError as exc:need("intent identity mismatch" in str(exc),"unexpected rejection")
        else:raise RuntimeError("accepted altered intent")
        rows.append(dict(task=t,positive=a,negative=b,intent_mutation="REJECTED"))
    t,good,_=tasks[0]
    for v in ([["h",[True]]],[["cx",[0,0]]],[["t",[0]]],[["h",[1]]],[["h",[0]]]*129):
        try:grade(t,{**good,"operations":v})
        except ValueError:pass
        else:raise RuntimeError("accepted invalid operations")
    return dict(schema="qcontract.agent-grader-calibration/v1",scope="public authored controls, not held-out cases or agent trials",positive=10,negative=10,intent_mutation_rejected=10,invalid_operations_rejected=5,agent_trials=0,rows=rows)
def main():
    if sys.argv[1]=="calibrate":
        result=calibration();Path(sys.argv[2]).write_bytes(canonical(result));print(json.dumps({k:v for k,v in result.items() if k!="rows"}))
    elif sys.argv[1]=="grade":
        result=grade(read(sys.argv[2]),read(sys.argv[3]));print(json.dumps(result))
        return 0 if result["accepted"] else 1
    else:raise ValueError("command")
    return 0
if __name__=="__main__":raise SystemExit(main())

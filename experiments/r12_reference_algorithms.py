"""Reference algorithm workloads on exact qualified installed core."""
import json,random,sys,hashlib
from pathlib import Path
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector,Pauli
from qcontract import Circuit,Observable,ContractIR,state_eigen,verify,compile_checked,run_checked
from qcontract.portable_report import make_report,check_report

def label(w,axes):
    return "".join(axes.get(i,"I") for i in reversed(range(w)))
def check(root,name,p,plan,q,expected):
    state=Statevector.from_instruction(q)
    oracle=[]
    for claim in plan.claims:
        o=claim.after;lab=("-" if o.sign else "")+label(o.width,{i:("I","X","Z","Y")[((o.x>>i)&1)+2*((o.z>>i)&1)] for i in range(o.width)})
        ev=state.expectation_value(Pauli(lab))
        oracle.append("PASS" if abs(ev-1)<1e-9 else "FAIL")
    got=[r.status for r in verify(p,plan)]
    assert got==oracle==expected,(name,got,oracle,expected)
    raw=make_report(p,plan);checked=check_report(p,plan,raw)
    assert checked.status=="valid" and [r.verdict for r in checked.rows]==expected
    if all(s=="PASS" for s in expected):
        a=compile_checked(p,plan);r=run_checked(a,plan)
        assert all(abs(r.expectation(c.after)-1)<1e-9 for c in plan.claims)
    else:
        try:compile_checked(p,plan)
        except ValueError:pass
        else:raise AssertionError("defective circuit compiled")
    d=root/name;d.mkdir()
    for n,data in (("program.json",p.to_json()),("contract.json",plan.to_json()),("evidence.json",raw)):
        (d/n).write_bytes(data)
    return {"id":name,"width":p.width,"program":p.digest,"contract":plan.digest,"expected":expected,"observed":got,"oracle":oracle,"evidence_sha256":hashlib.sha256(raw).hexdigest(),"passed":True}
def main(out):
    root=Path(out);root.mkdir();rng=random.Random(2026120112);rows=[]
    for n in range(2,8):
        w=n+1
        for k,secret in enumerate(rng.sample(range(1,1<<n),min(4,(1<<n)-1))):
            bits=[i for i in range(n) if secret>>i&1];mut=bits[0]
            # Intended output determined before building the implementation.
            specs=[state_eigen(f"data-{i}",observable=Observable.from_label(("-" if secret>>i&1 else "")+label(w,{i:"Z"}))) for i in range(n)]
            specs.append(state_eigen("workspace-minus",observable=Observable.from_label("-"+label(w,{n:"X"}))))
            plan=ContractIR(w,tuple(specs))
            for bad in (False,True):
                c=Circuit(w);q=QuantumCircuit(w)
                def add(g,*a):getattr(c,g)(*a);getattr(q,g)(*a)
                add("x",n)
                for i in range(w):add("h",i)
                for i in bits:
                    if not (bad and i==mut):add("cx",i,n)
                for i in range(n):add("h",i)
                expected=["FAIL" if bad and i==mut else "PASS" for i in range(w)]
                row=check(root,f"bv-{n}-{k}-{int(bad)}",c.snapshot(),plan,q,expected)
                row.update({"family":"bernstein-vazirani","secret":secret,"mutant":bad});rows.append(row)
    for w in range(3,9):
        for family in ("chain","cycle"):
            edges=[(i,i+1) for i in range(w-1)]+([(0,w-1)] if family=="cycle" else [])
            neighbors=[set() for _ in range(w)]
            for a,b in edges:neighbors[a].add(b);neighbors[b].add(a)
            plan=ContractIR(w,tuple(state_eigen(f"generator-{i}",observable=Observable.from_label(label(w,{**{j:"Z" for j in neighbors[i]},i:"X"}))) for i in range(w)))
            vertex=rng.randrange(w)
            for bad in (False,True):
                c=Circuit(w);q=QuantumCircuit(w)
                def add(g,*a):getattr(c,g)(*a);getattr(q,g)(*a)
                for i in range(w):add("h",i)
                for a,b in edges:add("h",b);add("cx",a,b);add("h",b)
                if bad:add("z",vertex)
                row=check(root,f"graph-{w}-{family}-{int(bad)}",c.snapshot(),plan,q,["FAIL" if bad and i==vertex else "PASS" for i in range(w)])
                row.update({"family":"graph-state","topology":family,"mutant":bad});rows.append(row)
    assert len(rows)==70 and len({r["id"] for r in rows})==70
    report={"schema":"qcontract.r12-reference/v1","candidate":"3c89fb1299fbbf49541a12b6eaed21caf08b8cc3","cases":len(rows),"verdicts":sum(len(r["observed"]) for r in rows),"passed":sum(r["passed"] for r in rows),"rows":rows,"scope":"authored ideal BV/graph fixtures; independent dense numerical oracle, portable replay, compile/run positive and rejection of mutants; no hardware or human study"}
    (root/"summary.json").write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!="rows"}))
if __name__=="__main__":main(sys.argv[1])

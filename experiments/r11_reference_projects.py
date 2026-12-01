"""Authored reference projects. Exact installed candidate, no hardware or user study."""
import json,sys,hashlib,itertools
from pathlib import Path
from qcontract import Circuit,Observable,ContractIR,transition,state_eigen,verify,compile_checked,run_checked
from qcontract.portable_report import make_report,check_report
from qcontract.domains import NamedDomain,CleanInput,RelativeAction,Reference,Correctable
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator,Pauli

def obs(w,wire_set,ch):
    return Observable.from_label("".join(ch if i in wire_set else "I" for i in reversed(range(w))))
def persist(root,name,p,plan,status,raw=None,extra=None):
    d=root/name;d.mkdir()
    (d/"program.json").write_bytes(p.to_json());(d/"contract.json").write_bytes(plan.to_json())
    if raw is not None:(d/"evidence.json").write_bytes(raw)
    if extra:
        for filename,data in extra.items():(d/filename).write_bytes(data)
    return {"case":name,"program":p.digest,"contract":plan.digest,"verdicts":status}
def parity(root):
    rows=[]
    for w in (4,5,6):
        # Require reversible XOR of selected data into target; all data unchanged.
        target=w-1;inputs=tuple(range(w-1))
        plan=ContractIR(w,tuple(transition(f"preserve-{i}",before=obs(w,{i},"Z"),after=obs(w,{i},"Z")) for i in inputs)+
            (transition("target parity",before=obs(w,set(range(w)),"Z"),after=obs(w,{target},"Z")),))
        for bad in (False,True):
            c=Circuit(w);q=QuantumCircuit(w)
            for i in inputs[:-1] if bad else inputs:c.cx(i,target);q.cx(i,target)
            p=c.snapshot();u=Operator(q).data
            truth=[]
            for k in range(1<<w):
                expected=k^(((k&((1<<target)-1)).bit_count()%2)<<target)
                truth.append(abs(u[expected,k]-1)<1e-9)
            got=[r.status for r in verify(p,plan)]
            want=["PASS"]*(w-1)+["FAIL" if bad else "PASS"]
            assert got==want and all(truth)==(not bad)
            raw=make_report(p,plan);ck=check_report(p,plan,raw)
            assert ck.status=="valid" and [r.verdict for r in ck.rows]==want
            if bad:
                try:compile_checked(p,plan)
                except ValueError:pass
                else:raise AssertionError("bad XOR accepted")
            else:
                a=compile_checked(p,plan);assert all(r.status=="PASS" for r in verify(a.program,plan))
                run_checked(a,plan)
            row=persist(root,f"parity-{w}-{int(bad)}",p,plan,got,raw)
            row.update({"project":"reversible-parity","oracle_columns":len(truth),"expected":want,"passed":True});rows.append(row)
    return rows
def phase(root):
    rows=[]
    for w in (3,4,5):
        a,b,c=0,1,w-1
        ref=Circuit(w).cx(a,b).t(b).cx(a,b).snapshot()
        contract=ContractIR(w,(NamedDomain("workspace-zero",CleanInput((c,))),
            NamedDomain("parity-phase",RelativeAction(Reference(w,ref.digest),(c,)))))
        qref=QuantumCircuit(w);qref.cx(a,b);qref.t(b);qref.cx(a,b);u=Operator(qref).data
        for wrong,dirty in itertools.product((False,True),repeat=2):
            builder=Circuit(w);q=QuantumCircuit(w)
            for g,*ws in [("cx",a,c),("cx",b,c),("tdg" if wrong else "t",c),("cx",b,c),("cx",a,c)]+([("x",c)] if dirty else []):
                getattr(builder,g)(*ws);getattr(q,g)(*ws)
            p=builder.snapshot();v=Operator(q).data
            clean=[i for i in range(1<<w) if not i&(1<<c)];unclean=[i for i in range(1<<w) if i&(1<<c)]
            clean_ok=np.linalg.norm(v[np.ix_(unclean,clean)])<1e-9
            a0=u[:,clean];b0=v[:,clean];phi=np.vdot(a0,b0)/len(clean)
            equal=abs(abs(phi)-1)<1e-9 and np.linalg.norm(b0-phi*a0)<1e-9
            want=["PASS" if x else "FAIL" for x in (clean_ok,equal)]
            got=[r.status for r in verify(p,contract,engine="native",references={ref.digest:ref})]
            assert got==want
            row=persist(root,f"phase-{w}-{int(wrong)}{int(dirty)}",p,contract,got,extra={"reference.json":ref.to_json()})
            row.update({"project":"workspace-phase-gadget","oracle_columns":len(clean),"expected":want,"passed":True,"portable_evidence":"not supported for native domain"});rows.append(row)
    return rows
def code(root):
    # Knill-Laflamme on span(|000>,|111>) for a bit-flip code.
    w=3;p=Circuit(w).snapshot();rows=[]
    stabilizers=(Observable.from_label("IZZ"),Observable.from_label("ZZI"))
    base=["III","IIX","IXI","XII"]
    for label in ("III","IIZ","IZI","ZII","XXI","XIX","IXX"):
        errors=tuple(Observable.from_label(s) for s in dict.fromkeys(base+[label]))
        labs=list(dict.fromkeys(base+[label]))
        plan=ContractIR(w,(NamedDomain("error-set",Correctable(stabilizers,errors)),))
        matrices=[Pauli(s).to_matrix() for s in labs]
        sub=np.eye(8,dtype=complex)[:,[0,7]]
        ok=True
        for e,f in itertools.product(matrices,repeat=2):
            m=sub.conj().T@e.conj().T@f@sub
            ok=ok and np.linalg.norm(m-np.trace(m)/2*np.eye(2))<1e-9
        want=["PASS" if ok else "FAIL"]
        got=[r.status for r in verify(p,plan,engine="native")]
        assert got==want,(label,got,want)
        row=persist(root,"code-"+label,p,plan,got)
        row.update({"project":"repetition-code-error-set","errors":labs,"oracle_pairs":len(matrices)**2,"expected":want,"passed":True,"portable_evidence":"not supported for native domain"});rows.append(row)
    return rows
def main(out):
    root=Path(out);root.mkdir();rows=[]
    for fn in (parity,phase,code):rows.extend(fn(root))
    assert len(rows)==25 and len({r["case"] for r in rows})==25
    for r in rows:
        d=root/r["case"]
        assert d.is_dir()
        assert hashlib.sha256((d/"program.json").read_bytes()).hexdigest()==r["program"]
        assert hashlib.sha256((d/"contract.json").read_bytes()).hexdigest()==r["contract"]
    result={"schema":"qcontract.r11-reference-projects/v1","candidate":"3c89fb1299fbbf49541a12b6eaed21caf08b8cc3","rows":rows,"cases":len(rows),"passed":sum(r["passed"] for r in rows),"verdicts":sum(len(r["verdicts"]) for r in rows),"scope":"three authored teaching/reference families; independent dense oracles on finite ideal models; no hardware, independent developers or native portable proofs"}
    (root/"summary.json").write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=="__main__":main(sys.argv[1])

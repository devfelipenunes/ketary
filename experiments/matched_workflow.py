"""Author-controlled matched development workflow, not a user/agent trial."""
import json, time, statistics, importlib.metadata as md
import numpy as np
import cirq, stim
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector, Operator, Pauli, Clifford
from qcontract_v0_preview import Circuit, Observable, ContractIR, state_eigen, transition, verify
from qcontract_v0_preview.portable_report import make_report, check_report

def label(n, pairs):
    return "".join(dict(pairs).get(i,"I") for i in reversed(range(n)))

def fixtures():
    n=4; g=[("h",0)]+[("cx",0,i) for i in range(1,n)]
    specs=[("coherence",None,"X"*n)]+[(f"correlation_{i}",None,label(n,[(0,"Z"),(i,"Z")])) for i in range(1,n)]
    yield "GHZ", n, specs, g, [
        ("correct",g,True),("allowed_double_H",g+[("h",2)]*2,True),
        ("allowed_stabilizer",g+[("z",0),("z",1)],True),
        ("phase",g+[("z",0)],False),("bit",g+[("x",2)],False),
        ("missing_link",g[:-1],False),("missing_H",g[1:],False),
        ("wrong_control",g[:-1]+[("cx",3,0)],False),
        ("nonclifford_phase",g+[("t",0)],False)]
    n=3; g=[("cx",0,1),("cx",0,2)]
    specs=[("X_control","XXX","IIX"),("Z_control","IIZ","IIZ")]
    for i in range(1,n):
        specs.extend([(f"X_{i}",label(n,[(i,"X")]),label(n,[(i,"X")])),
                      (f"Z_{i}",label(n,[(0,"Z"),(i,"Z")]),label(n,[(i,"Z")]))])
    yield "coherent_fanout",n,specs,g,[
        ("correct",g,True),("allowed_reorder",g[::-1],True),
        ("allowed_double_X",g+[("x",1)]*2,True),
        ("phase",g+[("z",0)],False),("target_phase",g+[("z",2)],False),
        ("bit",g+[("x",1)],False),("missing_link",g[:-1],False),
        ("reverse_control",g[:-1]+[("cx",2,0)],False),
        ("nonclifford_phase",g+[("t",0)],False)]

def plan_for(n,specs):
    return ContractIR(n,tuple(state_eigen(k,observable=Observable.from_label(b)) if a is None else
        transition(k,before=Observable.from_label(a),after=Observable.from_label(b)) for k,a,b in specs))

def ours(n,g):
    c=Circuit(n)
    for gate,*w in g: c.append(gate,*w)
    return c.snapshot()

def qiskit_circuit(n,g):
    c=QuantumCircuit(n)
    for gate,*w in g: getattr(c,gate)(*w)
    return c

def cirq_matrix(n,g):
    qs=cirq.LineQubit.range(n)
    gate_map={"h":cirq.H,"x":cirq.X,"z":cirq.Z,"cx":cirq.CNOT,"t":cirq.T}
    c=cirq.Circuit(cirq.I(q) for q in qs)
    for gate,*w in g: c.append(gate_map[gate](*(qs[i] for i in w)))
    return c.unitary(qubit_order=qs[::-1])

def pauli_matrix(s):
    mats={"I":np.eye(2),"X":np.array([[0,1],[1,0]]),"Y":np.array([[0,-1j],[1j,0]]),"Z":np.diag([1,-1])}
    out=np.ones((1,1),complex)
    for k in s: out=np.kron(out,mats[k])
    return out

def dense_props(u,specs):
    out=[]
    for _,a,b in specs:
        m=pauli_matrix(b)
        ok=np.allclose(m@u[:,0],u[:,0],atol=1e-10,rtol=0) if a is None else np.allclose(u.conj().T@m@u,pauli_matrix(a),atol=1e-10,rtol=0)
        out.append("PASS" if ok else "FAIL")
    return out

def stim_tableau(n,g):
    c=stim.Circuit(); c.append("I",[n-1])
    for gate,*w in g: c.append(gate.upper(),w)
    return stim.Tableau.from_circuit(c).inverse()

def stim_props(n,g,specs):
    tab=stim_tableau(n,g)
    rows=[]
    for _,a,b in specs:
        p=tab(stim.PauliString(b[::-1]))
        ok=(p.sign==1 and all(p[i] in (0,3) for i in range(n))) if a is None else p==stim.PauliString(a[::-1])
        rows.append("PASS" if ok else "FAIL")
    return rows

def qiskit_exact(n,g,specs):
    tab=Clifford(qiskit_circuit(n,g))
    rows=[]
    for _,a,b in specs:
        p=Pauli(b).evolve(tab,frame="h")
        ok=(p.phase==0 and not np.any(p.x)) if a is None else p==Pauli(a)
        rows.append("PASS" if ok else "FAIL")
    return rows

def stim_direct_prepare(n,g):
    # Text parser is an idiomatic bulk construction route; no tableau.
    c=stim.Circuit("\n".join([f"I {n-1}"]+[" ".join([op.upper(),*map(str,w)]) for op,*w in g]))
    return c

def stim_direct_query(c,specs):
    rows=[]
    for _,a,b in specs:
        p=stim.PauliString(b[::-1]).before(c)
        xs,_=p.to_numpy()
        ok=(p.sign==1 and not np.any(xs)) if a is None else p==stim.PauliString(a[::-1])
        rows.append("PASS" if ok else "FAIL")
    return rows

def qiskit_prepared_query(tab,specs):
    rows=[]
    for _,a,b in specs:
        p=Pauli(b).evolve(tab,frame="h")
        ok=(p.phase==0 and not np.any(p.x)) if a is None else p==Pauli(a)
        rows.append("PASS" if ok else "FAIL")
    return rows

def median_us(fn,repeats=5):
    fn(); times=[]
    for _ in range(repeats):
        t=time.perf_counter_ns();fn();times.append((time.perf_counter_ns()-t)/1000)
    return statistics.median(times)

def main():
    rows=[];scales=[];controls=[]
    for task,n,specs,g,variants in fixtures():
        plan=plan_for(n,specs)
        ref=Operator(qiskit_circuit(n,g)).data
        assert all(s=="PASS" for s in dense_props(ref,specs))
        for name,ops,valid in variants:
            p=ours(n,ops); u=Operator(qiskit_circuit(n,ops)).data
            target=ref[:,0] if task=="GHZ" else ref
            actual=u[:,0] if task=="GHZ" else u
            basis=bool(np.allclose(abs(actual)**2,abs(target)**2,atol=1e-10,rtol=0))
            phase=np.vdot(target,actual)/np.vdot(target,target)
            full=bool(abs(abs(phase)-1)<1e-10 and np.allclose(actual,phase*target,atol=1e-10,rtol=0))
            assert full==valid
            dense=dense_props(u,specs); cq=dense_props(cirq_matrix(n,ops),specs)
            assert dense==cq and all(s=="PASS" for s in dense)==valid
            q=[x.status for x in verify(p,plan)]
            unsupported=any(op[0]=="t" for op in ops)
            ss=qe=None
            if unsupported:
                assert all(x=="UNSUPPORTED" for x in q)
            else:
                ss=stim_props(n,ops,specs);qe=qiskit_exact(n,ops,specs)
                assert q==dense==ss==qe
            raw=make_report(p,plan); replay=check_report(p,plan,raw)
            if not unsupported: assert replay.status=="valid" and [x.verdict for x in replay.rows]==q
            rows.append(dict(task=task,case=name,expected_valid=valid,basis=basis,qiskit_full=full,
                qcontract=q,qiskit_dense=dense,cirq_dense=cq,stim=ss,qiskit_clifford=qe,
                replay=replay.status,report_bytes=len(raw),refuted=[specs[i][0] for i,s in enumerate(q) if s=="FAIL"]))
        # Fixed contract, damaged circuit, repair, and tampered evidence.
        original=ours(n,g); broken=ours(n,g+[("z",0)])
        assert any(x.status=="FAIL" for x in verify(broken,plan))
        raw=make_report(original,plan); assert check_report(broken,plan,raw).status=="invalid"
        limited=verify(original,plan,max_work=1)
        assert not all(x.status=="PASS" for x in limited)
        assert all(x.status=="PASS" for x in verify(original,plan))
        controls.append({"task":task,"stale_report_rejected":True,"budget_not_accepted":True,"repair_passed":True})
    for n in (16,64,256,1024):
        ops=[("h",0)]+[("cx",0,i) for i in range(1,n)]
        specs=[("global_X",None,"X"*n),("end_Z",None,label(n,[(0,"Z"),(n-1,"Z")]))]
        plan=plan_for(n,specs)
        for name,g in [("correct",ops),("phase",ops+[("z",0)])]:
            expected=["PASS","PASS"] if name=="correct" else ["FAIL","PASS"]
            p=ours(n,g)
            assert [x.status for x in verify(p,plan)]==stim_props(n,g,specs)==qiskit_exact(n,g,specs)==expected
            direct=stim_direct_prepare(n,g)
            prepared=Clifford(qiskit_circuit(n,g))
            assert stim_direct_query(direct,specs)==qiskit_prepared_query(prepared,specs)==expected
            # Input construction + exact property checks; not dense simulation or IO.
            scales.append({"width":n,"case":name,"status":expected,
                "qcontract_us":median_us(lambda:verify(ours(n,g),plan)),
                "stim_us":median_us(lambda:stim_props(n,g,specs)),
                "qiskit_us":median_us(lambda:qiskit_exact(n,g,specs)),
                "stim_direct_us":median_us(lambda:stim_direct_query(stim_direct_prepare(n,g),specs)),
                "qcontract_query_only_us":median_us(lambda:verify(p,plan)),
                "stim_direct_query_only_us":median_us(lambda:stim_direct_query(direct,specs)),
                "qiskit_prepared_query_only_us":median_us(lambda:qiskit_prepared_query(prepared,specs))})
    print(json.dumps({"scope":"author-created matched fixtures, no independent participants, shared CI timing",
        "versions":{k:md.version(k) for k in ("qcontract-v0-preview-local","qiskit","stim","cirq-core","numpy")},
        "cases":rows,"controls":controls,"scaling":scales},indent=2))
if __name__=="__main__":main()

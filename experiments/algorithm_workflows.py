"""Second wave: fixed semantic requirements, full admission accounting."""
import json, math, time, statistics, random, cProfile, pstats, io
from collections import Counter
from pathlib import Path
import numpy as np
import stim
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector, Operator, Pauli
from qcontract_v0_preview import Circuit, Observable, ContractIR, state_eigen, transition, verify, compile_checked
from qcontract_v0_preview.portable_report import make_report, check_report
from qcontract_v0_preview.portable_clifford import produce
from qcontract_v0_preview.composed_evidence import compose
from qcontract_v0_preview.wide_clifford import image

def label(n,w,axis="Z",neg=False):
    s=["I"]*n;s[n-1-w]=axis
    return ("-" if neg else "")+"".join(s)

def build(n,ops):
    c=Circuit(n)
    for g,*w in ops:c.append(g,*w)
    return c.snapshot()

def sdk(n,ops):
    c=QuantumCircuit(n)
    for g,*w in ops:getattr(c,g)(*w)
    return c

def lower(c):
    c=transpile(c,basis_gates=["h","s","sdg","x","z","cx","t","tdg"],optimization_level=0)
    return [(i.operation.name,*[c.find_bit(q).index for q in i.qubits]) for i in c.data]

def state_case(name,n,ops,labels,faults):
    plan=ContractIR(n,tuple(state_eigen(f"property_{i}",observable=Observable.from_label(s)) for i,s in enumerate(labels)))
    rows=[]
    for variant,g in [("correct",ops),("allowed_double_H",ops+[("h",0),("h",0)])]+faults:
        q=Statevector.from_instruction(sdk(n,g))
        expected=["PASS" if np.isclose(q.expectation_value(Pauli(s)),1,rtol=0,atol=1e-10) else "FAIL" for s in labels]
        p=build(n,g);out=verify(p,plan)
        actual=[r.status for r in out]
        assert all(a==e or a in ("UNSUPPORTED","INCONCLUSIVE") for a,e in zip(actual,expected))
        if variant.startswith("allowed") or variant=="correct":assert all(e=="PASS" for e in expected),(name,variant,expected)
        else:assert "FAIL" in expected,(name,variant,expected)
        row={"task":name,"variant":variant,"width":n,"gates":len(g),"expected":expected,"core":actual,
             "accepted":all(a=="PASS" for a in actual),"contract":plan.digest,"program":p.digest}
        if "--native" in __import__("sys").argv:
            native=[r.status for r in verify(p,plan,engine="native")]
            auto=[r.status for r in verify(p,plan,engine="auto")]
            assert all(a==e or a in ("INCONCLUSIVE","UNSUPPORTED") for a,e in zip(native,expected))
            assert auto==(actual if all(a in ("PASS","FAIL") for a in actual) else native)
            row.update(native=native,auto=auto)
        rows.append(row)
    return rows

def algorithms():
    rows=[]
    # Deferred-measurement teleportation: the third wire carries |+>, first two are not constrained.
    g=[("h",0),("h",1),("cx",1,2),("cx",0,1),("h",0),("cx",1,2),("h",2),("cx",0,2),("h",2)]
    rows+=state_case("E02 coherent teleportation of plus",3,g,["XII"],[("output_phase",g+[("z",2)])])
    # Deutsch-Jozsa affine oracle and BV, same circuit but different required postconditions.
    for mask in (0,1,2,3):
        g=[("x",2)]+[("h",i) for i in range(3)]+[("cx",i,2) for i in range(2) if mask>>i&1]+[("h",0),("h",1)]
        labels=[label(3,i,neg=bool(mask>>i&1)) for i in range(2)]
        rows+=state_case(f"E03 affine DJ mask {mask}",3,g,labels,[("wrong_result",g+[("x",0)])])
        rows+=state_case(f"E04 BV secret {mask}",3,g,labels+["-XII"],[("ancilla_phase",g+[("z",2)])])
    for marked in range(4):
        g=[("h",0),("h",1)]+[("x",w) for w in range(2) if not marked>>w&1]
        g += [("h",1),("cx",0,1),("h",1)]+[("x",w) for w in range(2) if not marked>>w&1]
        g += [("h",0),("h",1),("x",0),("x",1),("h",1),("cx",0,1),("h",1),("x",0),("x",1),("h",0),("h",1)]
        rows+=state_case(f"E05 Grover item {marked}",2,g,[label(2,i,neg=bool(marked>>i&1)) for i in range(2)],[("wrong_bit",g+[("x",0)])])
    def cs(a,b,inv=False):
        p,o=("tdg","t") if inv else ("t","tdg")
        return [(p,a),(p,b),("cx",a,b),(o,b),("cx",a,b)]
    swap=[("cx",0,1),("cx",1,0),("cx",0,1)]
    qft=[("h",1)]+cs(0,1)+[("h",0)]+swap
    inv=swap+[("h",0)]+cs(0,1,True)+[("h",1)]
    f=Operator(sdk(2,qft)).data
    assert np.allclose(f,np.exp(2j*np.pi*np.outer(np.arange(4),np.arange(4))/4)/2,atol=1e-10)
    rows+=state_case("E06 QFT inverse roundtrip",2,qft+inv,["IZ","ZI"],[("output_fault",qft+inv+[("x",0)])])
    for k in range(4):
        g=[("x",2),("h",0),("h",1)]+cs(0,2)*k
        if k&1:g += [("h",2),("cx",1,2),("h",2)]
        g+=inv
        rows+=state_case(f"E07 QPE phase {k}/4",3,g,[label(3,i,neg=bool(k>>i&1)) for i in range(2)]+["-ZII"],[("wrong_readout",g+[("x",0)])])
    for a in (0,1):
        for b in (0,1):
            c=QuantumCircuit(4)
            if a:c.x(0)
            if b:c.x(1)
            c.cx(0,2);c.cx(1,2);c.ccx(0,1,3)
            g=lower(c)
            rows+=state_case(f"E08 half adder {a}{b}",4,g,[label(4,2,neg=bool(a^b)),label(4,3,neg=bool(a&b))],[("sum_fault",g+[("x",2)])])
    # Encoding and coherent recovery for a known single bit flip, not physical fault tolerance.
    for wire in range(3):
        c=QuantumCircuit(3);c.h(0);c.cx(0,1);c.cx(0,2);c.x(wire);c.cx(0,2);c.cx(0,1);c.ccx(1,2,0)
        g=lower(c)
        rows+=state_case(f"E09 repetition recovery X{wire}",3,g,["IIX"],[("logical_phase",g+[("z",0)])])
    return rows

def maintenance():
    # Independent precondition/postcondition from H and S gate definitions.
    u=build(1,[("h",0)]);v=build(1,[("s",0)])
    x,y,z=map(Observable.from_label,("X","Y","Z"))
    a=transition("H maps Z to X",before=z,after=x);b=transition("S maps X to Y",before=x,after=y)
    ar,br=produce(u,a),produce(v,b)
    r=compose(u,a,ar,v,b,br)
    assert r.status=="valid" and verify(r.program,ContractIR(1,(r.claim,)))[0].status=="PASS"
    altered=build(1,[("s",0),("z",0)])
    assert compose(u,a,ar,altered,b,br).status=="invalid"
    bad=transition("mismatched",before=z,after=y)
    assert compose(u,a,ar,v,bad,produce(v,bad)).status=="invalid"
    assert compose(u,a,ar,v,b,br,max_work=1).status=="exhausted"
    plan=ContractIR(1,(r.claim,)); p=r.program
    revised=build(1,[("h",0),("s",0),("h",0),("h",0)])
    assert verify(revised,plan)[0].status=="PASS"
    art=compile_checked(revised,plan);assert len(art.program.operations)==2
    raw=make_report(p,plan)
    assert check_report(revised,plan,raw).status=="invalid"
    assert check_report(revised,plan,make_report(revised,plan)).status=="valid"
    return {"composition":"valid","stale_module_rejected":True,"intermediate_mismatch_rejected":True,
            "exhaustion_rejected":True,"refactor_passed":True,"checked_cancellation":True,"stale_report_rejected":True,
            "refactor_report_replayed":True,"scope":"two-module authored example; replay cost not amortized"}

def variational():
    # Numeric matched objectives only; arbitrary rotations not representable in current core.
    rows=[]
    for theta in (0.0,0.2,0.7,1.5):
        c=QuantumCircuit(1);c.ry(theta,0)
        got=float(Statevector.from_instruction(c).expectation_value(Pauli("Z")).real)
        assert np.isclose(got,math.cos(theta),atol=1e-10)
        rows.append({"task":"E10 VQE one-term objective","theta":theta,"numeric":got,"analytic":math.cos(theta),"core":"outside gate alphabet"})
    for gamma,beta in ((.2,.3),(.5,.7),(1.,.4)):
        c=QuantumCircuit(2);c.h(0);c.h(1);c.rzz(-gamma,0,1);c.rx(2*beta,0);c.rx(2*beta,1)
        got=float((1-Statevector.from_instruction(c).expectation_value(Pauli("ZZ")).real)/2)
        # Independent direct matrix exponential for commuting Pauli generators.
        X=np.array([[0,1],[1,0]],complex);Z=np.diag([1,-1]);I=np.eye(4);zz=np.kron(Z,Z)
        state=(math.cos(gamma/2)*I+1j*math.sin(gamma/2)*zz)@np.ones(4)/2
        rx=math.cos(beta)*np.eye(2)-1j*math.sin(beta)*X
        state=np.kron(rx,rx)@state
        expected=float((1-np.vdot(state,zz@state).real)/2)
        assert np.isclose(got,expected,atol=1e-10)
        rows.append({"task":"E11 QAOA single edge","gamma":gamma,"beta":beta,"numeric":got,"analytic":expected,"core":"outside gate alphabet"})
    for g in ("ry","rzz","rx"):
        try: Circuit(2).append(g,0)
        except ValueError:pass
        else:raise AssertionError("unknown gate accepted")
    return rows

def profile():
    n=1024;p=build(n,[("h",0)]+[("cx",0,i) for i in range(1,n)])
    plan=ContractIR(n,(state_eigen("coherence",observable=Observable(n,(1<<n)-1,0)),state_eigen("end",observable=Observable(n,0,1|(1<<(n-1))))))
    pr=cProfile.Profile();pr.enable()
    for _ in range(40):verify(p,plan)
    pr.disable();out=io.StringIO();pstats.Stats(pr,stream=out).sort_stats("cumulative").print_stats(20)
    return out.getvalue()
if __name__=="__main__":
    rows=algorithms()
    print(json.dumps({"scope":"author-controlled static ideal examples, not full algorithms or independent user trials","algorithm_cases":rows,
        "verdicts":dict(Counter(s for r in rows for s in r["core"])), "maintenance":maintenance(),
        "variational":variational(),"profile":profile()},indent=2))

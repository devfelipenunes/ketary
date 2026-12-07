"""Bounded semantic tasks: local exact decisions plus independent dense oracles.
No claim that the residual route proves arbitrary non-Clifford equivalence.
"""
import json
from pathlib import Path
import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.library import QFTGate
from qiskit.quantum_info import Operator, Pauli
from qcontract import transition
from qcontract.models import Operation, ProgramIR
from qcontract.structured_t import structured_transition, replay_structured
from qcontract.residual_equivalence import residual_equivalence, replay_residual
from qcontract.qiskit_adapter import to_qiskit

def op(g,*w): return Operation(g,w)
def prog(n,seq): return ProgramIR(n,tuple(seq))
def inverse(seq):
    return [op({"t":"tdg","tdg":"t","s":"sdg","sdg":"s"}.get(o.gate,o.gate),*o.wires) for o in reversed(seq)]
def dense(p): return Operator(to_qiskit(p))
def close(a,b): return np.allclose(a,b,atol=1e-10,rtol=0)

def cs(a,b,variant=0):
    phases=[op("t",a),op("t",b)]
    if variant==1: phases.reverse()
    if variant==2: phases.pop(0)
    return phases+[op("cx",a,b),op("tdg",b),op("cx",a,b)]
def qft2(a,b,v=0):
    return [op("h",b)]+cs(a,b,v)+[op("h",a),op("cx",a,b),op("cx",b,a),op("cx",a,b)]
def ccx(a,b,c,v=0):
    mid=[op("t",b),op("t",c)]
    if v==1: mid.reverse()
    if v==2: mid.pop(0)
    return [op("h",c),op("cx",b,c),op("tdg",c),op("cx",a,c),op("t",c),op("cx",b,c),op("tdg",c),op("cx",a,c)]+mid+[op("h",c),op("cx",a,b),op("t",a),op("tdg",b),op("cx",a,b)]
def ccz(v=0): return [op("h",2)]+ccx(0,1,2,v)+[op("h",2)]

def run():
    rows=[]
    def trans(name,n,seq,mut,before,after):
        claim=transition(name,before=before,after=after)
        for kind,ops,expect in (("baseline",seq,"PASS"),("mutant",mut,"FAIL")):
            p=prog(n,ops); u=dense(p).data
            oracle="PASS" if close(u.conj().T@Pauli(after).to_matrix()@u,Pauli(before).to_matrix()) else "FAIL"
            a=structured_transition(p,claim); b=replay_structured(p,claim)
            if oracle!=expect or a.status!=expect or a!=b: raise RuntimeError(name+" "+kind)
            rows.append(dict(task=name,kind=kind,route="structured-T",verdict=a.status,oracle=oracle,program=p.digest))
    def equiv(name,n,seq,ref,mut,target,output_check=None):
        reference=prog(n,ref)
        if not dense(reference).equiv(target): raise RuntimeError(name+" reference disagrees with independent target")
        for kind,ops,expect in (("baseline",seq,"PASS"),("mutant",mut,"FAIL")):
            p=prog(n,ops)
            oracle="PASS" if dense(p).equiv(target) else "FAIL"
            a=residual_equivalence(p,reference); b=replay_residual(p,reference)
            if oracle!=expect or a.status!=expect or a!=b: raise RuntimeError(name+" "+kind+" "+a.status)
            if output_check is not None and kind=="baseline": output_check(dense(p).data[:,0])
            rows.append(dict(task=name,kind=kind,route=a.route,verdict=a.status,oracle=oracle,program=p.digest,reference=reference.digest))
    t=[op("t",0)]
    trans("diagonal-population-invariance",1,t,t+[op("x",0)],"Z","Z")
    seq=[op("h",1),op("t",0),op("cx",0,1)]
    trans("target-observable-transport",2,seq,seq+[op("z",1)],"ZI","XI")
    seq=[op("t",0),op("tdg",1)]
    trans("two-wire-parity-invariance",2,seq,seq+[op("x",0)],"ZZ","ZZ")
    q=QuantumCircuit(1);q.s(0)
    equiv("phase-folding",1,t+t,[op("s",0)],t+t+t,Operator(q))
    equiv("inverse-cancellation",1,t+[op("tdg",0)],[],t,Operator(np.eye(2)))
    q=QuantumCircuit(2);q.t(0);q.tdg(1)
    equiv("diagonal-commutation",2,seq,list(reversed(seq)),t,Operator(q))
    q=QuantumCircuit(2);q.cs(0,1)
    equiv("controlled-S-decomposition",2,cs(0,1),cs(0,1,1),cs(0,1,2),Operator(q))
    f=Operator(QFTGate(2))
    equiv("QFT-two-wire",2,qft2(0,1),qft2(0,1,1),qft2(0,1,2),f)
    equiv("inverse-QFT-two-wire",2,inverse(qft2(0,1)),inverse(qft2(0,1,1)),inverse(qft2(0,1,2)),f.adjoint())
    q=QuantumCircuit(3);q.ccx(0,1,2)
    equiv("reversible-AND-Toffoli",3,ccx(0,1,2),ccx(0,1,2,1),ccx(0,1,2,2),Operator(q))
    h=[op("h",i) for i in range(3)];x=[op("x",i) for i in range(3)]
    diffusion=h+x+ccz()+x+h
    q=QuantumCircuit(3);q.h(range(3)); hm=Operator(q).data
    uniform=np.ones((8,1))/np.sqrt(8)
    oracle=np.diag([1]*7+[-1])
    goal=Operator((2*uniform@uniform.T-np.eye(8))@oracle@hm)
    def grover_out(v):
        if abs(abs(v[7])**2-25/32)>1e-10: raise RuntimeError("Grover probability")
    equiv("Grover-one-iteration-3-wire",3,h+ccz()+diffusion,h+ccz(1)+diffusion,h+ccz(2)+diffusion,goal,grover_out)
    pre=[op("x",2),op("h",0),op("h",1)]
    post=[op("h",2),op("cx",1,2),op("h",2)]+inverse(qft2(0,1))
    q=QuantumCircuit(3);q.x(2);q.h([0,1]);q.cs(0,2);q.cz(1,2);q.append(QFTGate(2).inverse(),[0,1])
    def qpe_out(v):
        if abs(abs(v[5])**2-1)>1e-10: raise RuntimeError("QPE output")
    equiv("QPE-discrete-quarter-phase",3,pre+cs(0,2)+post,pre+cs(0,2,1)+post,pre+cs(0,2,2)+post,Operator(q),qpe_out)
    # Explicit scope controls: true claim outside available algorithm is not PASS.
    c=transition("separated",before="Z",after="Z")
    separated=prog(1,[op("t",0),op("h",0),op("tdg",0)])
    if structured_transition(separated,c).status!="UNSUPPORTED" or replay_structured(separated,c).status!="UNSUPPORTED": raise RuntimeError("separated T admission")
    if residual_equivalence(separated,prog(1,[]),strict=True).status!="UNSUPPORTED": raise RuntimeError("strict phase admitted")
    data={"semantic_tasks":len({r["task"] for r in rows}),"cases":len(rows),"pass":sum(r["verdict"]=="PASS" for r in rows),"fail":sum(r["verdict"]=="FAIL" for r in rows),"scope_controls":3,"rows":rows,"limitations":"12 distinct verification intents, including gate identities, properties and small algorithms; not 12 independent full algorithms. Dense oracle numerical tolerance 1e-10. Residual verification relies on common-context trimming."}
    Path("qpu-application-review.json").write_text(json.dumps(data,indent=2))
    print({k:v for k,v in data.items() if k!="rows"})
if __name__=="__main__": run()

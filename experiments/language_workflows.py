"""Cross-language and variational numerical comparisons; not formal proof."""
import json,math,importlib.metadata as md
import numpy as np
import pennylane as qml
from qdk import qsharp
from qdk.test_utils import dump_operation_on_state
from qcontract_v0_preview import Circuit,Observable,ContractIR,state_eigen,verify

def main():
    rows=[]
    for name,suffix,expect in (("correct","",True),("phase","Z(qs[0]);",False),("double_h","H(qs[2]); H(qs[2]);",True)):
        code=f"operation GHZ_{name}(qs : Qubit[]) : Unit {{ H(qs[0]); CNOT(qs[0], qs[1]); CNOT(qs[0], qs[2]); CNOT(qs[0], qs[3]); {suffix} }}"
        qsharp.eval(code)
        state=np.array(dump_operation_on_state(f"GHZ_{name}",4),dtype=complex)
        ref=np.zeros(16,dtype=complex);ref[0]=ref[-1]=1/math.sqrt(2)
        actual=bool(np.isclose(abs(np.vdot(ref,state)),1,atol=1e-10,rtol=0))
        assert actual==expect
        p=Circuit(4).h(0).cx(0,1).cx(0,2).cx(0,3)
        if name=="phase":p.z(0)
        if name=="double_h":p.h(2).h(2)
        plan=ContractIR(4,tuple(state_eigen(l,observable=Observable.from_label(l)) for l in ("XXXX","IIZZ","IZIZ","ZIIZ")))
        status=[x.status for x in verify(p.snapshot(),plan)]
        assert all(s=="PASS" for s in status)==expect
        rows.append({"case":name,"qsharp_state_overlap":float(abs(np.vdot(ref,state))),"qsharp":actual,"qcontract":status,"expected":expect})
    d=qml.device("default.qubit",wires=1)
    @qml.qnode(d)
    def vqe(theta):
        qml.RY(theta,wires=0);return qml.expval(qml.Z(0))
    d2=qml.device("default.qubit",wires=2)
    @qml.qnode(d2)
    def qaoa(g,b):
        qml.Hadamard(0);qml.Hadamard(1);qml.IsingZZ(-g,wires=[0,1]);qml.RX(2*b,wires=0);qml.RX(2*b,wires=1)
        return qml.expval(qml.Z(0)@qml.Z(1))
    vr=[]
    for t in (0.,.2,.7,1.5):
        got=float(vqe(t));assert np.isclose(got,math.cos(t),atol=1e-10)
        vr.append({"task":"VQE","theta":t,"objective":got,"core":"outside gate alphabet"})
    for g,b in ((.2,.3),(.5,.7),(1.,.4)):
        got=(1-float(qaoa(g,b)))/2
        expected=(1+math.sin(g)*math.sin(4*b))/2
        assert np.isclose(got,expected,atol=1e-10),(got,expected)
        vr.append({"task":"QAOA","gamma":g,"beta":b,"objective":got,"core":"outside gate alphabet"})
    print(json.dumps({"qdk":md.version("qdk"),"pennylane":md.version("pennylane"),"qsharp_cases":rows,"variational":vr,
        "scope":"Q# simulator state overlap versus exact admitted QContract properties, PennyLane objectives; no productivity or proof ranking"},indent=2))
if __name__=="__main__":main()

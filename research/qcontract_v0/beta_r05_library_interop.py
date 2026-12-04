"""Research library inventory: executable reusable modules and static interoperability."""
import json
from qcontract import Circuit,ContractIR
from qcontract.sdk_workflow import bind
from qcontract.qiskit_adapter import to_qiskit,from_qiskit,export_qasm3
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
def ghz(n):
    if type(n) is not int or not 2<=n<=8:raise ValueError("width")
    c=Circuit(n).h(0)
    for i in range(1,n):c.cx(0,i)
    claims={"coherence":"X"*n}
    for i in range(1,n):
        label=["I"]*n;label[-1]="Z";label[-1-i]="Z";claims[f"pair{i}"]="".join(label)
    return c.snapshot(),ContractIR.states(n,**claims)
def parity():
    return Circuit(3).cx(0,2).cx(1,2).snapshot(),ContractIR.transitions(3,parity=("ZZZ","ZII"),target_x=("XII","XII"))
def qualify(p,intent,mutant):
    f=bind(intent);r=f.verify(p);r.require(portable=True)
    assert f.replay(p,r.evidence).established
    assert not f.verify(mutant).accepted
    assert not f.replay(mutant,r.evidence).established
    q=to_qiskit(p)
    assert from_qiskit(q)==p and "OPENQASM 3" in export_qasm3(p)
    return q
def main():
    for n in range(2,9):
        p,intent=ghz(n)
        mutant=Circuit.from_program(p).z(0).snapshot()
        q=qualify(p,intent,mutant)
        probs=Statevector.from_instruction(q).probabilities()
        assert abs(probs[0]-.5)<1e-12 and abs(probs[-1]-.5)<1e-12
    p,i=parity()
    q=qualify(p,i,Circuit(3).cx(0,2).snapshot())
    for x in range(8):
        initial=QuantumCircuit(3)
        for w in range(3):
            if x>>w&1:initial.x(w)
        probs=Statevector.from_instruction(initial.compose(q)).probabilities()
        target=x^((((x>>0)^(x>>1))&1)<<2)
        assert abs(probs[target]-1)<1e-12
    for invalid in (QuantumCircuit(1,1),QuantumCircuit(1)):
        if not invalid.num_clbits:invalid.reset(0)
        try:from_qiskit(invalid)
        except ValueError:pass
        else:raise AssertionError("unsupported admitted")
    print(json.dumps({"scope":"research modules, installed core static Qiskit subset and QASM export","ghz_widths":7,"parity_truth_table":8,"negative_controls":10}))
if __name__=="__main__":main()

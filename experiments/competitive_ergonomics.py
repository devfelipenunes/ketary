"""Matched authored Bell/GHZ expectations: source metrics, not user study."""
import json,sys,ast
from pathlib import Path
from importlib.metadata import version
import cirq
import pennylane as qml
from qcontract import Circuit,Observable,ContractIR,state_eigen,verify
SOURCES={
"qcontract":'''def check(w, mutant):
    intent = ContractIR(w, (state_eigen("correlation", observable=Observable.from_label("X"*w)),))
    circuit = Circuit(w).h(0)
    for i in range(1,w): circuit.cx(0,i)
    if mutant: circuit.z(0)
    return verify(circuit.snapshot(),intent)[0].status == "PASS"
''',
"cirq":'''def check(w, mutant):
    qubits = cirq.LineQubit.range(w)
    circuit = cirq.Circuit(cirq.H(qubits[0]))
    circuit.append(cirq.CNOT(qubits[0],q) for q in qubits[1:])
    if mutant: circuit.append(cirq.Z(qubits[0]))
    observable = cirq.PauliString({q:cirq.X for q in qubits})
    return abs(cirq.Simulator(dtype=complex).simulate_expectation_values(circuit,observables=[observable])[0]-1)<1e-7
''',
"pennylane":'''def check(w, mutant):
    device = qml.device("default.qubit", wires=w)
    @qml.qnode(device)
    def circuit():
        qml.Hadamard(0)
        for i in range(1,w): qml.CNOT(wires=[0,i])
        if mutant: qml.PauliZ(0)
        return qml.expval(qml.prod(*(qml.PauliX(i) for i in range(w))))
    return abs(float(circuit())-1)<1e-7
'''}
def main(out):
    rows=[]
    for name,source in SOURCES.items():
        scope=dict(globals());exec(source,scope)
        results=[bool(scope["check"](w,mut)) for w in range(2,7) for mut in (False,True)]
        assert results==[True,False]*5
        rows.append({"sdk":name,"source":source,"nonblank_lines":len(source.strip().splitlines()),"characters":len(source),"ast_nodes":sum(1 for _ in ast.walk(ast.parse(source))),"controls":10,"passed":True})
    report={"schema":"qcontract.authored-ergonomics/v1","cirq":version("cirq-core"),"pennylane":version("pennylane"),"rows":rows,"scope":"single author matched examples, imports excluded, source counts not productivity, exact contract vs numerical expectation"}
    Path(out).write_text(json.dumps(report));print(json.dumps(report))
if __name__=="__main__":main(sys.argv[1])

"""Optional adapter qualification inside installed Alpha environment."""
import pathlib,sys,json
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from research.qcontract_v0.models import ProgramIR,Operation
from research.qcontract_v0.qiskit_adapter import from_qiskit,to_qiskit,export_qasm3

def main():
    from qiskit import QuantumCircuit
    from qiskit.circuit import Parameter,Gate
    from qiskit.quantum_info import Operator
    import numpy as np
    p=ProgramIR(2,tuple(Operation(g,(0,1) if g=="cx" else (1,)) for g in ("h","s","sdg","x","z","cx","t","tdg")))
    qc=to_qiskit(p)
    assert from_qiskit(qc)==p
    text=export_qasm3(p)
    assert "OPENQASM 3" in text
    # Full eight-gate adapter roundtrip, not OpenQASM parser roundtrip.
    assert np.array_equal(Operator(qc).data,Operator(to_qiskit(from_qiskit(qc))).data)
    cases=[]
    q=QuantumCircuit(2,2);q.measure(0,0);cases.append(q)
    q=QuantumCircuit(2);q.reset(0);cases.append(q)
    q=QuantumCircuit(2);q.rz(Parameter("theta"),0);cases.append(q)
    q=QuantumCircuit(2);q.global_phase=0.1;cases.append(q)
    q=QuantumCircuit(2);q.append(Gate("h",1,[]),[0]);cases.append(q)
    for q in cases:
        try:from_qiskit(q)
        except ValueError:pass
        else:raise AssertionError("unsafe adapter admission")
    print(json.dumps({"scope":"static canonical gates, OpenQASM3 export only tested","gates":8,"negative_controls":len(cases),"digest":p.digest}))
if __name__=="__main__":main()

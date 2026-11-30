"""Six-family ideal controls, generic compilation; never contacts a provider."""
import json
import numpy as np
from qiskit import QuantumCircuit,transpile
from qiskit.circuit.library import QFTGate
from qiskit.quantum_info import Statevector,Pauli
from qiskit.transpiler import CouplingMap

def pzero(c,wire=None):
    s=Statevector.from_instruction(c)
    return float(s.probabilities(qargs=None if wire is None else [wire])[0])
def parity(c):
    return float(Statevector.from_instruction(c).expectation_value(Pauli("X"*c.num_qubits)).real)
def bell(n,fault):
    c=QuantumCircuit(n);c.h(0)
    for i in range(1,n):c.cx(0,i)
    if fault:c.z(0)
    return c
def dj(fault):
    c=QuantumCircuit(3);c.x(2);c.h(range(3))
    if fault:c.cx(0,2)
    c.h([0,1]);return c
def teleport(fault):
    # Coherent correction, not hardware mid-circuit measurement/feed-forward.
    c=QuantumCircuit(3);c.ry(0.7,0);c.h(1);c.cx(1,2)
    c.cx(0,1);c.h(0);c.cx(1,2);c.cz(0,2)
    if fault:c.x(2)
    c.ry(-0.7,2);return c
def qft(fault):
    c=QuantumCircuit(3);c.x(0);c.append(QFTGate(3),range(3))
    if fault:c.z(0)
    c.append(QFTGate(3).inverse(),range(3));c.x(0);return c
def repetition(fault):
    # One deterministic bit flip; negative control omits recovery.
    c=QuantumCircuit(3);c.x(0);c.cx(0,1);c.cx(0,2);c.x(0)
    c.cx(0,1);c.cx(0,2)
    if not fault:c.ccx(1,2,0)
    c.x(0);return c
def main():
    rows=[]
    for name,build,metric,wants in [
        ("bell",lambda f:bell(2,f),parity,(1,-1)),
        ("ghz",lambda f:bell(4,f),parity,(1,-1)),
        ("deutsch-jozsa",dj,lambda c:float(Statevector.from_instruction(c).probabilities([0,1])[0]),(1,0)),
        ("coherent-teleportation",teleport,lambda c:pzero(c,2),(1,np.sin(0.7)**2)),
        ("qft-roundtrip",qft,pzero,(1,0)),
        ("repetition-bit-flip",repetition,lambda c:pzero(c,0),(1,0))]:
        for fault,want in zip((False,True),wants,strict=True):
            c=build(fault);observed=metric(c)
            assert np.isclose(observed,want,rtol=0,atol=1e-10),(name,fault,observed,want)
            m=c.copy()
            if name in ("bell","ghz"):m.h(range(c.num_qubits))
            m.measure_all()
            t=transpile(m,coupling_map=CouplingMap.from_line(c.num_qubits),basis_gates=["rz","sx","x","cx"],seed_transpiler=17,optimization_level=1)
            rows.append(dict(family=name,control="negative" if fault else "positive",ideal=float(want),observed=observed,generic_depth=t.depth(),generic_ops=dict(t.count_ops())))
    assert len(rows)==12
    print(json.dumps(dict(status="offline-only",physical_jobs=0,rows=rows,scope="Ideal Qiskit reference and synthetic line compilation; not QContract verification or IBM target"),indent=2))
if __name__=="__main__":main()

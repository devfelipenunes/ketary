"""Optional Qiskit adapter for canonical static unitary gate subset.

Trusted Python QuantumCircuit objects only. No arbitrary custom definitions,
measurements, resets, control flow, symbolic parameters or nonzero phase.
"""
from .models import ProgramIR,Operation

def from_qiskit(qc):
    from qiskit import QuantumCircuit
    from qiskit.circuit.library import HGate,SGate,SdgGate,XGate,ZGate,CXGate,TGate,TdgGate
    classes=(HGate,SGate,SdgGate,XGate,ZGate,CXGate,TGate,TdgGate)
    allowed={t:c for c in classes for t in (c,type(c()))}
    if type(qc) is not QuantumCircuit or qc.num_parameters or qc.global_phase!=0 or qc.num_clbits:
        raise ValueError("unsupported circuit type, phase, parameters or classical wires")
    ops=[]
    for inst in qc.data:
        g=inst.operation
        cls=allowed.get(type(g))
        if cls is None or g.base_class is not cls or inst.clbits or g.params or g.num_clbits:
            raise ValueError("unsupported gate: "+g.name)
        if g.mutable and g.definition!=cls().definition:
            raise ValueError("modified canonical gate definition")
        ops.append(Operation(g.name,tuple(qc.find_bit(w).index for w in inst.qubits)))
    return ProgramIR(qc.num_qubits,tuple(ops))

def to_qiskit(program):
    from qiskit import QuantumCircuit
    if type(program) is not ProgramIR:raise TypeError("ProgramIR")
    qc=QuantumCircuit(program.width)
    for op in program.operations:getattr(qc,op.gate)(*op.wires)
    return qc

def export_qasm3(program):
    from qiskit.qasm3 import dumps
    return dumps(to_qiskit(program))

def import_qasm3(source):
    # Uses the optional standard Qiskit parser, not a new QContract language.
    from qiskit.qasm3 import loads
    if type(source) is not str or len(source)>8_000_000:raise ValueError("bounded QASM text")
    return from_qiskit(loads(source))

"""Round 3: real Ketary export, batch, sparse Clifford+T, leakage witnesses.
Research-only paths, not public APIs. No timing thresholds.
"""


from qiskit.circuit.library import HGate,SGate,SdgGate,XGate,ZGate,CXGate,TGate,TdgGate


CLASSES=(HGate,SGate,SdgGate,XGate,ZGate,CXGate,TGate,TdgGate)


CODES={k:i for i,k in enumerate(CLASSES)}


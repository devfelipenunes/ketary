"""Qualify OpenQASM 3 roundtrip with optional pinned parser; trusted inputs only."""
import importlib.metadata as md
import json,random
from qcontract_v0_preview import Circuit
from qcontract_v0_preview.qiskit_adapter import export_qasm3,import_qasm3,to_qiskit
from qiskit.quantum_info import Operator
import numpy as np

def main():
    rows=[]
    for n in (2,3,4):
        for seed in range(12):
            rng=random.Random(seed+n)
            c=Circuit(n)
            for g in ("h","s","sdg","x","z","cx","t","tdg"):
                c.append(g,*rng.sample(range(n),2 if g=="cx" else 1))
            for _ in range(16):
                g=rng.choice(("h","s","sdg","x","z","cx","t","tdg"))
                c.append(g,*rng.sample(range(n),2 if g=="cx" else 1))
            p=c.snapshot()
            q=import_qasm3(export_qasm3(p))
            assert p==q,(p,q)
            e=float(np.max(np.abs(Operator(to_qiskit(p)).data-Operator(to_qiskit(q)).data)))
            assert e<=1e-12
            rows.append({"width":n,"seed":seed,"digest":p.digest,"error":e})
    bad=[
        'qubit[2] q; bit c; c = measure q[0];',
        'qubit[2] q; reset q[0];',
        'input float theta; qubit[2] q; rz(theta) q[0];',
        'qubit[2] q; rx(0.123) q[0];',
        'qubit[2] q; gphase(0.1);',
        'qubit[2] q; gate myh a { h a; } myh q[0];',
    ]
    for body in bad:
        source='OPENQASM 3.0;\ninclude "stdgates.inc";\n'+body
        try:import_qasm3(source)
        except Exception:pass
        else:raise AssertionError("unsupported source admitted: "+body)
    print(json.dumps({"schema":"qcontract.interop.pilot/v1","versions":{k:md.version(k) for k in ("qiskit","qiskit-qasm3-import")},"rows":rows,"rejected":len(bad),"scope":"canonical static subset, trusted QASM source, not arbitrary QASM or sandbox"},indent=2))
if __name__=="__main__":main()

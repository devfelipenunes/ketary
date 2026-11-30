"""Offline preflight only; no credentials, runtime client or physical submission."""
import json,math
import numpy as np
from qiskit import QuantumCircuit,transpile
from qiskit.transpiler import CouplingMap
from qiskit.quantum_info import Statevector,Pauli

def main():
    rows=[]
    for n in (2,4):
        for fault in (False,True):
            c=QuantumCircuit(n);c.h(0)
            for i in range(1,n):c.cx(0,i)
            if fault:c.z(0)
            s=Statevector.from_instruction(c)
            for label in ("X"*n,"Z"+"I"*(n-2)+"Z"):
                want=-1 if fault and label[0]=="X" else 1
                exact=float(s.expectation_value(Pauli(label)).real);assert np.isclose(exact,want)
                # Generic line topology, not an IBM target.
                measured=c.copy()
                for wire,axis in enumerate(label[::-1]):
                    if axis=="X":measured.h(wire)
                measured.measure_all()
                compiled=transpile(measured,coupling_map=CouplingMap.from_line(n),basis_gates=["rz","sx","x","cx"],seed_transpiler=17,optimization_level=1)
                rows.append({"width":n,"fault":fault,"observable":label,"ideal":exact,"generic_depth":compiled.depth(),
                             "generic_ops":dict(compiled.count_ops()),"physical_job":None})
    print(json.dumps({"status":"offline-preflight","physical_jobs":0,"scope":"generic line topology only; no IBM target, calibration, or shot estimates","rows":rows},indent=2))
if __name__=="__main__":main()

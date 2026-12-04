"""Research: reusable explicitly mapped clean-workspace module."""
import json
from qcontract import Circuit, ContractIR
from qcontract.clean_modules import Module,verify_clean,replay_clean
from qcontract.sdk_workflow import bind
from qcontract.models import ProgramIR,Operation
from qcontract.qiskit_adapter import to_qiskit
from qiskit.quantum_info import Operator
import numpy as np
from itertools import permutations

def reusable():
    # data 0, output 1, scratch 2: compute-copy-uncompute.
    return Module(Circuit(3).cx(0,2).cx(2,1).cx(0,2).snapshot(),(2,))

def main():
    checks=0
    for wires in permutations(range(4),3):
        m=reusable().embed(4,wires)
        r=verify_clean(m);assert r.status=="PASS" and replay_clean(m,r)=="valid"
        u=Operator(to_qiskit(m.program)).data
        # Independent truth table on clean input, including arbitrary spectator.
        for i in range(16):
            if i>>wires[2]&1:continue
            target=i^(((i>>wires[0])&1)<<wires[1])
            assert np.allclose(u[:,i],np.eye(16)[:,target],atol=1e-12,rtol=0)
            checks+=1
        # Repeated composition returns identity on the clean subspace.
        twice=m.repeat(2);assert verify_clean(twice).status=="PASS"
        u2=Operator(to_qiskit(twice.program)).data
        assert np.allclose(u2,np.eye(16),atol=1e-12,rtol=0)
    bad=Module(Circuit(3).cx(0,2).cx(2,1).snapshot(),(2,))
    assert verify_clean(bad).status=="FAIL"
    try:reusable().embed(4,(0,0,1))
    except ValueError:pass
    else:raise AssertionError("aliased mapping")
    print(json.dumps({"scope":"clean-input Clifford module; not public API","mappings":24,"column_checks":checks,"negative_controls":2}))
if __name__=="__main__":main()

"""Research reusable reversible linear arithmetic: fanout and parity."""
import json
from qcontract import Circuit,ContractIR
from qcontract.sdk_workflow import bind
from qcontract.qiskit_adapter import to_qiskit
from qiskit.quantum_info import Operator
import numpy as np
def fanout(n):
    if type(n) is not int or not 2<=n<=5:raise ValueError("width")
    c=Circuit(n)
    for i in range(1,n):c.cx(0,i)
    claims={"control_z":("I"*(n-1)+"Z","I"*(n-1)+"Z"),"control_x":("I"*(n-1)+"X","X"*n)}
    for i in range(1,n):
        a=["I"]*n;b=["I"]*n;a[-1]=a[-1-i]="Z";b[-1-i]="Z"
        claims[f"target_z{i}"]=("".join(a),"".join(b))
    return c.snapshot(),ContractIR.transitions(n,**claims)
def main():
    count=0
    for n in range(2,6):
        p,intent=fanout(n);flow=bind(intent);r=flow.verify(p);r.require(portable=True)
        assert flow.replay(p,r.evidence).established
        u=Operator(to_qiskit(p)).data
        for x in range(1<<n):
            y=x^(((1<<n)-2) if x&1 else 0)
            assert np.allclose(u[:,x],np.eye(1<<n)[:,y],atol=1e-12,rtol=0);count+=1
        bad=Circuit(n).snapshot()
        assert not flow.verify(bad).accepted and not flow.replay(bad,r.evidence).established
    print(json.dumps({"scope":"ideal reversible linear fanout module, no general arithmetic or hardware claim","widths":4,"basis_columns":count,"negative_controls":4}))
if __name__=="__main__":main()

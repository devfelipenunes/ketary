"""Finite-family evidence bundle: exact per-member replay, no symbolic claim."""
import json,hashlib
from qcontract import ContractIR,transition
from qcontract.finite_phase import phase
from qcontract.sdk_workflow import bind
from qcontract.models import canonical
from qcontract.qiskit_adapter import to_qiskit
from qiskit.quantum_info import Operator
import numpy as np

DOMAIN=(0,2,4,6)
INTENT=ContractIR(1,(transition("Z invariant",before="Z",after="Z"),))
def identity(domain):
    return hashlib.sha256(canonical({"schema":"research.phase-family/v1","domain":domain,"intent":INTENT.digest})).hexdigest()
def produce():
    rows=[]
    for k in DOMAIN:
        p=phase(1,0,k);r=bind(INTENT).verify(p);r.require(portable=True)
        rows.append((k,p.digest,r.evidence))
    return identity(DOMAIN),tuple(rows)
def replay(bundle):
    if type(bundle) is not tuple or len(bundle)!=2:return False
    d,rows=bundle
    if d!=identity(DOMAIN) or type(rows) is not tuple or len(rows)!=len(DOMAIN):return False
    for k,row in zip(DOMAIN,rows):
        if type(row) is not tuple or len(row)!=3 or type(row[0]) is not int or row[0]!=k:return False
        p=phase(1,0,k)
        if p.digest!=row[1] or not bind(INTENT).replay(p,row[2]).established:return False
    return True
def main():
    d,rows=produce();assert replay((d,rows))
    for k in DOMAIN:
        assert np.allclose(Operator(to_qiskit(phase(1,0,k))).data,np.diag([1,np.exp(1j*np.pi*k/4)]),atol=1e-12,rtol=0)
    k,h,e=rows[0]
    mutants=[("0"*64,rows),(d,rows[:-1]),(d,rows[::-1]),(d,((k,h,e+b" "),)+rows[1:]),(d,((True,h,e),)+rows[1:]),(d,((k,"0"*64,e),)+rows[1:])]
    assert not any(replay(m) for m in mutants)
    print(json.dumps({"scope":"complete enumeration of declared finite Clifford phase family only","members":len(rows),"negative_controls":len(mutants)}))
if __name__=="__main__":main()

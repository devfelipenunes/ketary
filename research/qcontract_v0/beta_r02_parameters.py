"""Finite parameter family prototype; no symbolic or arbitrary-angle proof."""
import hashlib,json
from dataclasses import dataclass
from qcontract import transition
from qcontract.models import canonical,wire_check,width_check
from qcontract.finite_phase import phase
from qcontract.sdk_workflow import bind
from qcontract import ContractIR
from qcontract.qiskit_adapter import to_qiskit
from qiskit.quantum_info import Operator
import numpy as np

@dataclass(frozen=True)
class PhaseFamily:
    width:int
    wire:int
    domain:tuple
    def __post_init__(self):
        width_check(self.width);wire_check(self.wire,self.width)
        if type(self.domain) is not tuple or not 1<=len(self.domain)<=8 or any(type(k) is not int or not 0<=k<8 for k in self.domain) or tuple(sorted(set(self.domain)))!=self.domain:raise ValueError("canonical finite domain")
    @property
    def digest(self):
        return hashlib.sha256(canonical({"schema":"research.phase-family/v1","width":self.width,"wire":self.wire,"domain":self.domain})).hexdigest()
    def bind(self,k):
        if type(k) is not int or k not in self.domain:raise ValueError("out of domain")
        p=phase(self.width,self.wire,k)
        identity=hashlib.sha256(canonical({"family":self.digest,"value":k,"program":p.digest})).hexdigest()
        return p,identity

def main():
    f=PhaseFamily(1,0,tuple(range(8)))
    flow=bind(ContractIR(1,(transition("Z preserved",before="Z",after="Z"),)))
    rows=[]
    for k in f.domain:
        p,d=f.bind(k)
        assert np.allclose(Operator(to_qiskit(p)).data,np.diag([1,np.exp(1j*np.pi*k/4)]),atol=1e-12,rtol=0)
        # Exact proof only if the admitted route establishes and replays it.
        r=flow.verify(p)
        established=False
        if r.accepted and r.portable_complete:
            established=flow.replay(p,r.evidence).established
            assert established
        if k%2==0:assert established
        rows.append({"k":k,"binding":d,"program":p.digest,"verdict":r.rows[0].verdict,"exact_replay":established})
    assert len({r["binding"] for r in rows})==8
    assert PhaseFamily(1,0,(0,2)).bind(0)[1]!=f.bind(0)[1]
    for bad in (-1,8,True,1.0,None):
        try:f.bind(bad)
        except ValueError:pass
        else:raise AssertionError("invalid binding")
    print(json.dumps({"scope":"finite enumeration, no all-real symbolic claim","rows":rows,"all_members_established":all(r["exact_replay"] for r in rows),"negative_controls":5}))
if __name__=="__main__":main()

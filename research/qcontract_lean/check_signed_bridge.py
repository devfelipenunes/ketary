"""Compare Lean-exported two-gate traces with the pinned installed wheel."""
import json,sys,itertools
from pathlib import Path
from qcontract_v0_preview import Circuit,Observable,transition,ContractIR
from qcontract_v0_preview.models import canonical
from qcontract_v0_preview.wide_clifford import image
from qcontract_v0_preview.portable_clifford import produce,replay
from qcontract_v0_preview.next_session import VerificationSession
G=("h","s","sdg","x","z","cx")
def main():
    rows={}
    for line in Path(sys.argv[1]).read_text().splitlines():
        if line.startswith("PAIR_ROW,"):
            _,g,h,*vs=line.split(",");x,z,s,u,v,t,a,b,c=map(int,vs)
            key=(g,h,x,z,s);assert key not in rows;rows[key]=((u,v,t),(a,b,c))
    assert set(rows)==set(itertools.product(G,G,range(4),range(4),range(2)))
    n=0;session=VerificationSession()
    for (g,h,x,z,s),(mid,end) in rows.items():
        circuit=Circuit(2)
        # Heisenberg replay traverses reverse program order.
        for op in (h,g):circuit.append(op,*( (0,1) if op=="cx" else (0,) ))
        p=circuit.snapshot();after=Observable(2,x,z,s)
        before=Observable(2,*end)
        result=image(p,after,certificate=True)
        assert result.image==before and tuple(o.mask_for(2) for o in result.trace)==(mid,end)
        for flip in (False,True):
            expected="FAIL" if flip else "PASS"
            target=Observable(2,before.x,before.z,before.sign^int(flip))
            claim=transition("phase",before=target,after=after)
            raw=produce(p,claim);assert raw is not None
            rr=replay(p,claim,raw)
            assert (rr.status,rr.verdict,rr.checked_steps)==("valid",expected,2)
            assert session.evaluate(p,ContractIR(2,(claim,)),evidence=True).rows[0].verdict==expected
            obj=json.loads(raw);obj["trace"][0][2]^=1
            assert replay(p,claim,canonical(obj)).status=="invalid"
            n+=1
    print(json.dumps(dict(status="passed",traces=len(rows),verdict_controls=n,mutated_trace_controls=n,
          scope="Two-wire, two-gate ordered traces, fixed wires; no general refinement theorem"),indent=2))
if __name__=="__main__":main()

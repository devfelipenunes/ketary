"""Finite cross-check of Lean exported model against exact installed candidate."""
import json,sys
from pathlib import Path
from qcontract_v0_preview import Circuit,Observable,ContractIR,transition
from qcontract_v0_preview.next_session import VerificationSession
from qcontract_v0_preview.portable_clifford import produce

def main():
    z=Observable.from_label("Z");total=0;accepted=0;rejected=0
    fixtures={}
    for line in Path(sys.argv[1]).read_text().splitlines():
        if not line.startswith("BRIDGE|"):continue
        _,raw,b,ok,charge,cold,hot=line.split("|")
        costs=tuple(map(int,raw.split(",")));budget=int(b)
        assert (costs,budget) not in fixtures
        fixtures[costs,budget]=(ok=="true",int(charge),int(cold),int(hot))
    assert len(fixtures)==588
    for (costs,budget),(ok,charge,cold,hot) in fixtures.items():
        leaves=[]
        for i,n in enumerate(costs):
            c=Circuit(1)
            for _ in range(n):c.z(0)
            p=c.snapshot();claim=transition(str(i),before=z,after=z)
            leaves.append((p,claim,produce(p,claim)))
        leaves=tuple(leaves);s=VerificationSession()
        a=s.compose(leaves,max_work=budget,incremental=False)
        b=s.compose(leaves,max_work=budget)
        h=s.compose(leaves,max_work=budget)
        if ok:
            assert a.status==b.status==h.status=="valid"
            assert a.checked_steps==b.logical_steps==h.logical_steps==charge
            assert b.replayed_steps==cold and h.replayed_steps==hot and h.hits==len(costs)
            assert (a.program,a.claim)==(b.program,b.claim)==(h.program,h.claim)
            assert s.evaluate(h.program,ContractIR(1,(h.claim,))).accepted
            accepted+=1
        else:
            assert a.status==b.status==h.status=="exhausted"
            # Warm cache must not bypass logical budget.
            assert s.compose(leaves).status=="valid"
            assert s.compose(leaves,max_work=budget).status=="exhausted"
            rejected+=1
        total+=1
    print(json.dumps(dict(status="passed",fixtures=total,admitted=accepted,rejected=rejected,
        scope="Finite conformance; widths 1, 1-3 leaves, costs 0-3, Z-preserving programs; not a refinement proof"),indent=2))
if __name__=="__main__":main()

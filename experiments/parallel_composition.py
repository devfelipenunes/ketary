"""Independent composition/replay and malformed-evidence controls."""
import json,random,sys
from pathlib import Path
from qcontract import Circuit,Observable,ContractIR,transition,verify
from qcontract.wide_clifford import image
from qcontract.portable_clifford import produce
from qcontract.next_session import VerificationSession
from qcontract.models import canonical
def main(out):
    rng=random.Random(2026120303);rows=[]
    for i in range(400):
        w=rng.randint(2,8);parts=[]
        for k in range(3):
            c=Circuit(w)
            for _ in range(8):
                g=rng.choice(("h","s","sdg","x","z","cx"));getattr(c,g)(*rng.sample(range(w),2 if g=="cx" else 1))
            parts.append(c.snapshot())
        # Derive compatible boundaries backwards; portable replay is separate.
        end=Observable(w,rng.getrandbits(w),rng.getrandbits(w),rng.randrange(2));leaves=[]
        for k,p in reversed(list(enumerate(parts))):
            before=image(p,end).image;claim=transition(str(k),before=before,after=end)
            leaves.insert(0,(p,claim,produce(p,claim)));end=before
        leaves=tuple(leaves);s=VerificationSession(cache_entries=4,cache_bytes=1_000_000)
        lin=s.compose(leaves,incremental=False);cold=s.compose(leaves);warm=s.compose(leaves)
        assert lin.status==cold.status==warm.status=="valid"
        assert lin.program==warm.program and lin.claim==warm.claim and warm.hits==3 and warm.replayed_steps==0
        assert verify(warm.program,ContractIR(w,(warm.claim,)))[0].status=="PASS"
        # Three independent negative controls after successful cache admission.
        p,c,raw=leaves[1];obj=json.loads(raw);obj["verdict"]="FAIL"
        tampered=leaves[:1]+((p,c,canonical(obj)),)+leaves[2:]
        rejected=s.compose(tampered).status
        reordered=s.compose(tuple(reversed(leaves))).status
        # A reversed chain can coincidentally have compatible interfaces;
        # explicitly break the middle signed boundary instead.
        wrong=transition(c.name,before=Observable(w,c.before.x,c.before.z,1-c.before.sign),after=c.after)
        invalid=s.compose(leaves[:1]+((p,wrong,raw),)+leaves[2:]).status
        quota=s.compose(leaves,max_work=1).status
        assert rejected=="invalid" and invalid=="invalid" and quota=="exhausted"
        s.clear();assert s.compose(leaves).hits==0
        rows.append({"id":i,"width":w,"program":warm.program.digest,"warm_hits":warm.hits,"replayed":warm.replayed_steps,"tampered":rejected,"broken_boundary":invalid,"reordered":reordered,"quota":quota,"passed":True})
    report={"schema":"qcontract.parallel-composition/v1","fronts":["F06","F08"],"cases":len(rows),"rows":rows,"passed":len(rows),"scope":"400 independent seeded chains, linear/cold/warm/replay/identity/negative/quota controls; trusted process not malicious memory modification"}
    Path(out).write_text(json.dumps(report));print(json.dumps({k:v for k,v in report.items() if k!="rows"}))
if __name__=="__main__":main(sys.argv[1])

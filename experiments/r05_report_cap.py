"""Real 8 MB cap stress and reduced-cap boundary sweeps on installed core."""
import json,random,sys,hashlib
from pathlib import Path
from unittest.mock import patch
from qcontract import Circuit,Observable,ContractIR,state_eigen,transition,verify
from qcontract.wide_clifford import image
from qcontract.models import canonical
from qcontract.portable_report import make_report,check_report,MAX_BYTES
from qcontract.next_session import VerificationSession
def validate(p,plan,raw,cap):
    assert len(raw)<=cap
    obj=json.loads(raw);assert len(obj["rows"])==len(plan.claims)
    expected=verify(p,plan)
    assert [r["status"] for r in obj["rows"]]==[r.status for r in expected]
    assert [r["name"] for r in obj["rows"]]==[c.name for c in plan.claims]
    check=check_report(p,plan,raw)
    assert check.status in ("valid","partial")
    for i,row in enumerate(check.rows):
        if row.status=="valid":assert row.verdict==expected[i].status
        else:assert row.status=="unavailable" and row.verdict is None
    # Even a changed producer verdict on a missing certificate cannot be trusted.
    for i,row in enumerate(check.rows):
        if row.status=="unavailable":
            altered=json.loads(raw);altered["rows"][i]["status"]="PASS"
            checked=check_report(p,plan,canonical(altered))
            assert checked.status=="partial" and checked.rows[i].verdict is None
            break
    for i,row in enumerate(check.rows):
        if row.status=="valid":
            altered=json.loads(raw);altered["rows"][i]["status"]="FAIL" if row.verdict=="PASS" else "PASS"
            assert check_report(p,plan,canonical(altered)).status=="invalid"
            break
    return {"size":len(raw),"cap":cap,"status":check.status,"verified":sum(r.status=="valid" for r in check.rows),"unavailable":sum(r.status=="unavailable" for r in check.rows),"sha256":hashlib.sha256(raw).hexdigest()}
def main(out):
    rng=random.Random(2026120622);rows=[]
    for w,n,gates in ((512,32,2048),(1024,64,3072),(1024,32,4096)):
        c=Circuit(w)
        for i in range(gates):
            g=rng.choice(("h","s","sdg","x","z","cx"));getattr(c,g)(*rng.sample(range(w),2 if g=="cx" else 1))
        p=c.snapshot()
        claims=[]
        for i in range(n):
            o=Observable(w,rng.getrandbits(w),rng.getrandbits(w),rng.randrange(2))
            before=image(p,o).image
            if i%2:before=Observable(w,before.x,before.z,1-before.sign)
            claims.append(transition(f"real-{i}",before=before,after=o))
        plan=ContractIR(w,tuple(claims))
        raw=make_report(p,plan);v=validate(p,plan,raw,MAX_BYTES)
        assert v["status"]=="partial" and v["verified"]>0 and v["unavailable"]>0
        s=VerificationSession().evaluate(p,plan,evidence=True)
        assert s.wide_evidence==raw and not s.portable_evidence_complete
        rows.append({"kind":"real-cap","width":w,"claims":n,"gates":gates,**v})
    for w in (8,32,64):
        c=Circuit(w).h(0)
        for i in range(1,w):c.cx(0,i)
        p=c.snapshot();o=Observable.from_label("X"*w)
        plan=ContractIR(w,tuple(state_eigen(f"case-{i}-é",observable=Observable(w,o.x,o.z,i%2)) for i in range(8)))
        full=make_report(p,plan);obj=json.loads(full)
        minimal=canonical({**obj,"rows":[{**r,"image":None,"evidence":None} for r in obj["rows"]]})
        for cap in sorted({len(minimal),len(minimal)+1,len(full)//2,len(full)-1,len(full),len(full)+1}):
            if cap<len(minimal):continue
            with patch.dict(make_report.__globals__,{"MAX_BYTES":cap}):
                raw=make_report(p,plan);v=validate(p,plan,raw,cap)
                if cap>=len(full):assert raw==full
                rows.append({"kind":"boundary","width":w,"claims":8,**v})
        with patch.dict(make_report.__globals__,{"MAX_BYTES":len(minimal)-1}):
            try:make_report(p,plan)
            except ValueError as exc:assert str(exc)=="report byte cap"
            else:raise AssertionError("impossible mandatory metadata admitted")
    report={"schema":"qcontract.r05-report-cap/v1","real_cap":MAX_BYTES,"cases":len(rows),"rows":rows,"scope":"real 8 MB cap, reduced exact boundaries, no certificate means no independently verified verdict; no quota or schema change"}
    Path(out).write_text(json.dumps(report));print(json.dumps(report))
if __name__=="__main__":main(sys.argv[1])

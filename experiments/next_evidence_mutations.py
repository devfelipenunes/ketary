"""Adversarial regression of existing evidence boundaries, no new runtime API."""
import copy,json,random
from collections import Counter
from unittest.mock import patch
from qcontract_v0_preview import Circuit,Observable,ContractIR,state_eigen,transition
from qcontract_v0_preview.models import canonical
from qcontract_v0_preview.portable_report import make_report,check_report,CheckedReport,CheckedRow
from qcontract_v0_preview.portable_clifford import produce,replay
from qcontract_v0_preview.next_session import VerificationSession

def changed(obj,path,value):
    d=copy.deepcopy(obj);node=d
    for k in path[:-1]:node=node[k]
    node[path[-1]]=value
    return canonical(d)

def main():
    rng=random.Random(72041);counts=Counter()
    for n in (2,8,64,1024):
        for defect in (False,True):
            c=Circuit(n).h(0).cx(0,n-1)
            if defect:c.z(0)
            p=c.snapshot()
            obs=Observable(n,1|(1<<(n-1)),0)
            plan=ContractIR(n,(state_eigen("phase",observable=obs),state_eigen("correlation",observable=Observable(n,0,1|(1<<(n-1))))))
            s=VerificationSession()
            report=s.evaluate(p,plan,evidence=True)
            assert report.portable_evidence_complete and report.accepted==not_defect(defect)
            raw=report.wide_evidence;obj=json.loads(raw)
            assert check_report(p,plan,raw).status=="valid"
            wrong="PASS" if defect else "FAIL"
            cert=obj["rows"][0]["evidence"]
            mutations=[
              (["schema"],"other"),(["program"],"0"*64),(["contract"],"0"*64),(["width"],True),
              (["max_work"],False),(["evidence_work"],0),(["rows",0,"name"],"wrong"),
              (["rows",0,"status"],wrong),(["rows",0,"route"],"unsupported"),
              (["rows",0,"quota"],True),(["rows",0,"logical_work"],-1),
              (["rows",0,"image",2],1-obj["rows"][0]["image"][2]),
              (["rows",0,"evidence","program_digest"],"0"*64),
              (["rows",0,"evidence","trace",0,2],1-cert["trace"][0][2]),
              (["rows",0,"evidence","trace"],cert["trace"][:-1]),
              (["rows",0,"evidence","verdict"],"FAIL"),
              (["rows"],obj["rows"][::-1]),
              (["rows",0,"evidence"],None)]
            bad=[changed(obj,a,b) for a,b in mutations]
            bad += [raw+b" ", b'{"schema":0,'+raw[1:], raw[:-1], b"\xff", b"[]", b"null"]
            for b in bad:
                assert check_report(p,plan,b).status=="invalid",(n,defect,b[:120])
                counts["invalid_reports"]+=1
            # Removing both certificate and image is explicitly partial, never complete.
            d=copy.deepcopy(obj);d["rows"][0]["image"]=d["rows"][0]["evidence"]=None
            checked=check_report(p,plan,canonical(d))
            assert checked.status=="partial" and checked.rows[0].verdict is None
            counts["partial_not_proof"]+=1
            assert check_report(p,plan,raw,max_work=1).status=="partial"
            counts["replay_budget"]+=1
            # An internal producer or checker failure must not become a returned acceptance.
            with patch("qcontract_v0_preview.next_session._report_from_verdicts",return_value=bad[1]):
                try:s.evaluate(p,plan,evidence=True)
                except RuntimeError:counts["producer_fail_closed"]+=1
                else:raise AssertionError("invalid producer accepted")
            mismatched=CheckedReport("valid",(CheckedRow("phase","valid",wrong),CheckedRow("correlation","valid","PASS")))
            with patch("qcontract_v0_preview.next_session.check_report",return_value=mismatched):
                try:s.evaluate(p,plan,evidence=True)
                except RuntimeError:counts["checker_disagreement"]+=1
                else:raise AssertionError("checker disagreement accepted")
            # Same session recovers after a producer failure.
            assert s.evaluate(p,plan,evidence=True)==report
            counts["recovery"]+=1
        # Composition cache must never convert tampered bytes or failed verdicts into PASS.
        p=Circuit(n).h(0).snapshot()
        z=Observable(n,0,1);x=Observable(n,1,0)
        claim=transition("h",before=z,after=x);raw=produce(p,claim)
        s=VerificationSession();leaf=(p,claim,raw)
        assert s.compose((leaf,)).status=="valid"
        assert s.compose((leaf,)).hits==1
        obj=json.loads(raw)
        variants=[changed(obj,["trace",0,2],1-obj["trace"][0][2]),changed(obj,["verdict"],"FAIL"),
                  changed(obj,["claim","name"],"other"),raw+b" ",b"{}"]
        for b in variants:
            for incremental in (False,True):
                assert s.compose(((p,claim,b),),incremental=incremental).status=="invalid"
                counts["composition_tamper"]+=1
        false=transition("false",before=Observable(n,0,1,1),after=x)
        neg=produce(p,false);assert replay(p,false,neg).verdict=="FAIL"
        for _ in range(2):
            assert s.compose(((p,false,neg),)).status=="invalid"
            counts["negative_not_cached"]+=1
        assert s.compose((leaf,)).hits==1
        counts["valid_cache_preserved"]+=1
    print(json.dumps({"scope":"authored negative controls on existing APIs; no proof against hostile in-process Python; repeated in two installed profiles","counts":dict(counts),"total":sum(counts.values())},indent=2))
def not_defect(defect):
    return not defect
if __name__=="__main__":main()

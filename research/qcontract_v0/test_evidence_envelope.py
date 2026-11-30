import json,unittest
from research.qcontract_v0.models import ProgramIR,Operation,Observable,canonical
from research.qcontract_v0.contracts import ContractIR,Claim
from research.qcontract_v0.evidence_envelope import make_envelope,check_envelope
from research.qcontract_v0.verification_summary import summarize

class EnvelopeTests(unittest.TestCase):
    def setUp(self):
        self.p=ProgramIR(2,(Operation("h",(0,)),Operation("cx",(0,1))))
        x=Observable.from_label("XX")
        self.plan=ContractIR(2,(Claim("pass","state-eigen",x),Claim("fail","state-eigen",Observable(2,x.x,x.z,1))))
    def test_replay_and_exhaustion(self):
        raw=make_envelope(self.p,self.plan)
        checked=check_envelope(self.p,self.plan,raw)
        self.assertEqual(checked["status"],"valid")
        self.assertEqual([r["checked_verdict"] for r in checked["rows"]],["PASS","FAIL"])
        limited=check_envelope(self.p,self.plan,raw,max_work=1)
        self.assertEqual(limited["status"],"partial")
        self.assertTrue(all(r["checked_verdict"] is None for r in limited["rows"]))
    def test_summary_is_not_proof(self):
        raw=json.loads(make_envelope(self.p,self.plan))
        raw["clifford_report"]=None
        out=check_envelope(self.p,self.plan,canonical(raw))
        self.assertEqual(out["status"],"partial")
        self.assertTrue(all(r["checked_verdict"] is None for r in out["rows"]))
        t=self.p.then(ProgramIR(2,(Operation("t",(0,)),)))
        out=check_envelope(t,self.plan,make_envelope(t,self.plan))
        self.assertEqual(out["status"],"partial")
        self.assertTrue(all(r["claimed_status"]=="UNSUPPORTED" and r["checked_verdict"] is None for r in out["rows"]))
    def test_tamper(self):
        raw=make_envelope(self.p,self.plan)
        for k,v in (("status","FAIL"),("semantic_id","0"*64),("references",["0"*64]),("evidence",{"kind":"engine-result-only","independently_replayed":True})):
            obj=json.loads(raw);obj["summary"]["rows"][0][k]=v
            self.assertEqual(check_envelope(self.p,self.plan,canonical(obj))["status"],"invalid")
        obj=json.loads(raw);obj["summary"]["contract"]="0"*64
        self.assertEqual(check_envelope(self.p,self.plan,canonical(obj))["status"],"invalid")

if __name__=="__main__":unittest.main()

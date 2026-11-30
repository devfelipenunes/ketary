"""Seeded bounded malformed declarative input controls, not exhaustive fuzzing."""
import json,random,unittest
from research.qcontract_v0.models import ProgramIR,Observable,Operation,canonical
from research.qcontract_v0.contracts import Claim,ContractIR
from research.qcontract_v0.portable_report import make_report,check_report
class DeclarativeTests(unittest.TestCase):
    def test_reject_malformed_fields(self):
        p=ProgramIR(2,(Operation("h",(0,)),Operation("cx",(0,1))))
        o=Observable.from_label("XX")
        plan=ContractIR(2,(Claim("state","state-eigen",o),))
        rng=random.Random(20261130)
        for _ in range(128):
            v=rng.choice([True,False,None,[],{},-1,1025,1.25,"unknown"])
            a=p.to_data();a["operations"][0]["wires"]=[v]
            with self.assertRaises((ValueError,TypeError)):ProgramIR.from_json(canonical(a))
            b=plan.to_data();b["claims"][0]["after"]["sign"]=v
            with self.assertRaises((ValueError,TypeError)):ContractIR.from_json(canonical(b))
        raw=make_report(p,plan)
        for _ in range(128):
            d=json.loads(raw)
            d["rows"][0]["evidence"]["trace"][rng.randrange(2)][2]=rng.choice([True,False,None,-1,2,"0",[],{}])
            self.assertEqual(check_report(p,plan,canonical(d)).status,"invalid")
        for raw in (b'{"x":1,"x":2}',b"["*2000+b"]"*2000,b"\xff",b"{"):
            with self.assertRaises((ValueError,TypeError)):ProgramIR.from_json(raw)
            with self.assertRaises((ValueError,TypeError)):ContractIR.from_json(raw)
            self.assertEqual(check_report(p,plan,raw).status,"invalid")
if __name__=="__main__":unittest.main()

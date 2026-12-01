import json,unittest
from unittest.mock import patch
from research.qcontract_v0.models import ProgramIR,Operation,Observable,canonical
from research.qcontract_v0.contracts import Claim,ContractIR
from research.qcontract_v0.portable_report import make_report,check_report

class ReportTests(unittest.TestCase):
    def fixture(self,n=2):
        p=ProgramIR(n,(Operation("h",(0,)),)+tuple(Operation("cx",(0,i)) for i in range(1,n)))
        x=Observable(n,(1<<n)-1,0);z=Observable(n,0,1)
        plan=ContractIR(n,(Claim("map","transition",x,z),Claim("state","state-eigen",x),
                          Claim("refutation","state-eigen",Observable(n,x.x,x.z,1))))
        return p,plan
    def test_wide_and_budget(self):
        for n in (2,64,1024):
            p,c=self.fixture(n)
            raw=make_report(p,c)
            checked=check_report(p,c,raw)
            self.assertEqual(checked.status,"valid")
            self.assertEqual([x.verdict for x in checked.rows],["PASS","PASS","FAIL"])
            partial=check_report(p,c,raw,max_work=n)
            self.assertEqual(partial.status,"partial")
            self.assertEqual([x.status for x in partial.rows],["valid","exhausted","exhausted"])
            self.assertEqual(check_report(p,c,make_report(p,c,max_work=1)).status,"partial")
            self.assertEqual(check_report(p,c,make_report(p,c,evidence_work=1)).status,"partial")
    def test_reserve_all_mandatory_rows_under_cap(self):
        p,c=self.fixture(64)
        full=make_report(p,c);obj=json.loads(full)
        first_only={**obj,"rows":[obj["rows"][0]]}
        minimal={**obj,"rows":[{**r,"image":None,"evidence":None} for r in obj["rows"]]}
        # Old producer can fit the first certificate by itself, then
        # exceed the cap when appending mandatory trailing metadata.
        cap=len(canonical(first_only))+1
        self.assertLess(len(canonical(minimal)),cap)
        self.assertLess(cap,len(full))
        with patch.dict(make_report.__globals__,{"MAX_BYTES":cap}):
            raw=make_report(p,c)
            self.assertLessEqual(len(raw),cap)
            got=check_report(p,c,raw)
            self.assertEqual(got.status,"partial")
            self.assertEqual(len(got.rows),len(c.claims))
            expected=("PASS","PASS","FAIL")
            for i,row in enumerate(got.rows):
                if row.status=="valid":self.assertEqual(row.verdict,expected[i])
                else:
                    self.assertEqual(row.status,"unavailable")
                    self.assertIsNone(row.verdict)
            self.assertTrue(any(r.status=="unavailable" for r in got.rows))
            # All row names and original producer verdicts retained.
            self.assertEqual([r["status"] for r in json.loads(raw)["rows"]],list(expected))
        # Normal unbounded output bytes remain unchanged.
        self.assertEqual(make_report(p,c),full)

    def test_tampering(self):
        p,c=self.fixture()
        raw=make_report(p,c)
        for key,value in (("program","0"*64),("contract","0"*64),("width",True),("schema","other"),("max_work",True)):
            d=json.loads(raw);d[key]=value
            self.assertEqual(check_report(p,c,canonical(d)).status,"invalid")
        for key,value in (("status","FAIL"),("quota",True),("image",[0,1,1]),("logical_work",0)):
            d=json.loads(raw);d["rows"][0][key]=value
            self.assertEqual(check_report(p,c,canonical(d)).status,"invalid")
        d=json.loads(raw);d["rows"][0]["evidence"]["trace"][0][2]^=1
        self.assertEqual(check_report(p,c,canonical(d)).status,"invalid")
        d=json.loads(raw);d["rows"][0]["image"]=d["rows"][0]["evidence"]=None
        self.assertEqual(check_report(p,c,canonical(d)).status,"partial")
        self.assertEqual(check_report(p,c,raw+b" ").status,"invalid")
    def test_unsupported(self):
        p=ProgramIR(1,(Operation("t",(0,)),))
        z=Observable(1,0,1)
        c=ContractIR(1,(Claim("z","transition",z,z),))
        r=check_report(p,c,make_report(p,c))
        self.assertEqual(r.status,"partial")
        self.assertIsNone(r.rows[0].verdict)
if __name__=="__main__":unittest.main()

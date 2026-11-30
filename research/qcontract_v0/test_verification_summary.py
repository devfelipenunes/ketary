import unittest,json
from research.qcontract_v0.models import ProgramIR,Observable,Operation,canonical
from research.qcontract_v0.contracts import Claim,ContractIR
from research.qcontract_v0.verification_summary import summarize,semantic_id

class SummaryTests(unittest.TestCase):
    def test_identity_and_status(self):
        p=ProgramIR(2,(Operation("h",(0,)),Operation("cx",(0,1))))
        x=Observable.from_label("XX");z=Observable.from_label("IZ")
        c=Claim("transition","transition",x,z)
        renamed=Claim("renamed","transition",x,z)
        mutant=Claim("mutant","transition",x,Observable(2,z.x,z.z,1))
        self.assertEqual(semantic_id(2,c),semantic_id(2,renamed))
        self.assertNotEqual(semantic_id(2,c),semantic_id(2,mutant))
        plan=ContractIR(2,(c,mutant))
        r=summarize(p,plan,max_work=4)
        self.assertEqual((r["program"],r["contract"]),(p.digest,plan.digest))
        self.assertEqual([v["status"] for v in r["rows"]],["PASS","FAIL"])
        self.assertEqual([v["resources"]["reported_query_work"] for v in r["rows"]],[2,2])
        self.assertTrue(all(not v["evidence"]["independently_replayed"] for v in r["rows"]))
        self.assertEqual(json.loads(canonical(r)),r)
        self.assertEqual([v["status"] for v in summarize(p,plan,max_work=1)["rows"]],["INCONCLUSIVE"]*2)
        t=p.then(ProgramIR(2,(Operation("t",(0,)),)))
        self.assertEqual([v["status"] for v in summarize(t,plan)["rows"]],["UNSUPPORTED"]*2)
if __name__=="__main__":unittest.main()

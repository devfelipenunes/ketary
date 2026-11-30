import unittest
from unittest.mock import patch
from research.qcontract_v0.models import ProgramIR,Operation,Observable
from research.qcontract_v0.contracts import Claim,ContractIR
from research.qcontract_v0.domains import NamedDomain,CleanInput
from research.qcontract_v0.engine_selection import select,verify

def plan(n):
    o=Observable(n,0,1)
    return ContractIR(n,(Claim("a","transition",o,o),Claim("b","state-eigen",o)))

class SelectionTests(unittest.TestCase):
    def test_wide_without_native(self):
        for n in (2,64,128,1024):
            p=ProgramIR(n,(Operation("z",(0,)),))
            with patch("research.qcontract_v0.engine_selection.verify_program",side_effect=AssertionError("native called")):
                r=verify(p,plan(n),max_work=2)
            self.assertEqual([(x.status,x.route,x.logical_work) for x in r],[("PASS","wide-clifford",1)]*2)
            self.assertEqual([x.status for x in verify(p,plan(n),max_work=1)],["INCONCLUSIVE"]*2)
    def test_route_nonclifford_and_domains(self):
        for n in (2,128):
            p=ProgramIR(n,(Operation("t",(0,)),))
            self.assertEqual(select(p,plan(n)).engine,"native" if n<=64 else "unsupported")
            self.assertEqual(select(p,plan(n),engine="wide-clifford").engine,"unsupported")
        p=ProgramIR(128)
        c=ContractIR(128,(NamedDomain("clean",CleanInput((1,))),))
        self.assertEqual(verify(p,c)[0].status,"UNSUPPORTED")
        self.assertEqual(verify(p,plan(128),engine="native")[0].status,"UNSUPPORTED")
    def test_invalid(self):
        with self.assertRaises(ValueError):verify(ProgramIR(2),plan(3))
        with self.assertRaises(ValueError):verify(ProgramIR(2),plan(2),max_work=True)
        with self.assertRaises(ValueError):verify(ProgramIR(2),plan(2),engine="mystery")

class SharedAdmissionTests(unittest.TestCase):
    def test_shared_digest_preserves_reports(self):
        from unittest.mock import PropertyMock, patch
        from research.qcontract_v0.models import ProgramIR,Operation,Observable
        from research.qcontract_v0.contracts import Claim,ContractIR
        from research.qcontract_v0.engine_selection import verify
        from research.qcontract_v0.wide_clifford import transition,state_eigen
        p=ProgramIR(2,(Operation("h",(0,)),Operation("cx",(0,1))))
        z=Observable.from_label("IZ"); x=Observable.from_label("XX")
        claims=(Claim("all","transition",x,z),Claim("state","state-eigen",x),
                Claim("negative","state-eigen",Observable(2,x.x,x.z,1)))
        plan=ContractIR(2,claims)
        for budget in (1,3,6,2_000_000):
            want=tuple(transition(p,c.before,c.after,max_work=budget//3) if c.domain=="transition"
                       else state_eigen(p,c.after,max_work=budget//3) for c in claims) if budget>=3 else ()
            digest=p.digest
            with patch.object(ProgramIR,"digest",new_callable=PropertyMock,return_value=digest) as get:
                rows=verify(p,plan,max_work=budget,engine="wide-clifford")
                self.assertEqual(get.call_count,1)
            if want:self.assertEqual(tuple(r.detail for r in rows),want)
            else:self.assertTrue(all(r.status=="INCONCLUSIVE" for r in rows))

if __name__=="__main__":unittest.main()

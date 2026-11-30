import unittest,random,math
from fractions import Fraction as F
from research.qcontract_v0.models import ProgramIR,Operation,Observable
from research.qcontract_v0.contracts import Claim
from research.qcontract_v0.certified_pauli import pauli_difference,produce_image,replay_bound,replay_state
def o(label):return Observable.from_label(label)
class CertifiedPauliTests(unittest.TestCase):
    def test_norm(self):
        self.assertEqual(pauli_difference(o("X"),o("X")).upper,F(0))
        for a,b in (("X","-X"),("ZI","IZ"),("I","Z"),("XX","YY")):
            i=pauli_difference(o(a),o(b));self.assertEqual((i.lower,i.upper),(F(2),F(2)))
        for bits in (1,16,32,64):
            i=pauli_difference(o("X"),o("Z"),bits=bits)
            self.assertLess(i.lower*i.lower,2)
            self.assertGreater(i.upper*i.upper,2)
            self.assertEqual(i.upper-i.lower,F(1,1<<bits))
            self.assertEqual(i.classify(F(3,2)),"PASS")
            self.assertEqual(i.classify(F(1)),"INCONCLUSIVE" if bits==1 else "FAIL")
    def test_replayed_bound(self):
        p=ProgramIR(2,(Operation("h",(0,)),Operation("cx",(0,1))))
        a,raw=produce_image(p,o("XX"))
        self.assertEqual(a,o("IZ"))
        for before,status in (("IZ","PASS"),("IX","FAIL"),("II","FAIL")):
            c=Claim("bound","transition",o("XX"),o(before))
            s,i=replay_bound(p,c,a,raw)
            self.assertEqual(s,"valid")
            self.assertEqual(i.classify(F(1)),status)
        for after,want in (("XX","PASS"),("-XX","FAIL"),("IX","FAIL")):
            a,raw=produce_image(p,o(after))
            c=Claim("state","state-eigen",o(after))
            self.assertEqual(replay_state(p,c,a,raw),("valid",want))
            self.assertEqual(replay_state(p,c,a,b"bad"),("invalid",None))
            self.assertEqual(replay_state(p,c,a,raw,max_work=1),("exhausted",None))
    def test_wide(self):
        n=1024
        p=ProgramIR(n,(Operation("h",(0,)),)+tuple(Operation("cx",(0,i)) for i in range(1,n)))
        after=Observable(n,(1<<n)-1,0)
        a,raw=produce_image(p,after)
        self.assertEqual(replay_state(p,Claim("s","state-eigen",after),a,raw),("valid","PASS"))
        self.assertEqual(replay_state(p,Claim("s","state-eigen",after),Observable(n,a.x,a.z,a.sign^1),raw),("invalid",None))
if __name__=="__main__":unittest.main()

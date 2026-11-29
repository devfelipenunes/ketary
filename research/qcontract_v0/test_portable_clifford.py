import itertools
import json
import random
import unittest
from research.qcontract_v0.models import ProgramIR,Operation,Observable,canonical
from research.qcontract_v0.contracts import Claim
from research.qcontract_v0.portable_clifford import produce,replay,independent_step
from research.qcontract_v0.wide_clifford import image

def claim(before,after):
    return Claim("transition","transition",after,before)

class EvidenceTests(unittest.TestCase):
    def test_independent_gate_agreement(self):
        for g in ("h","s","sdg","x","z","cx"):
            for w in ((0,1),(1,0)) if g=="cx" else ((0,),(1,)):
                op=Operation(g,w)
                p=ProgramIR(2,(op,))
                for x,z,s in itertools.product(range(4),range(4),range(2)):
                    o=Observable(2,x,z,s)
                    self.assertEqual(independent_step(o,op),image(p,o).image)

    def test_width_ladder_and_refutations(self):
        for n in (64,128,256,512,1024):
            p=ProgramIR(n,(Operation("h",(0,)),)+tuple(Operation("cx",(0,i)) for i in range(1,n)))
            after=Observable(n,(1<<n)-1,0)
            for s in (0,1):
                c=claim(Observable(n,0,1,s),after)
                raw=produce(p,c)
                r=replay(p,c,raw)
                self.assertEqual((r.status,r.verdict,r.checked_steps),("valid","PASS" if s==0 else "FAIL",n))
                self.assertEqual(replay(p,c,raw,max_work=1).status,"exhausted")

    def test_seeded_circuits(self):
        rng=random.Random(574)
        for _ in range(120):
            n=8
            ops=[]
            for _ in range(32):
                g=rng.choice(("h","s","sdg","x","z","cx"))
                ops.append(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))))
            p=ProgramIR(n,tuple(ops))
            o=Observable(n,rng.randrange(1<<n),rng.randrange(1<<n),rng.randrange(2))
            c=claim(image(p,o).image,o)
            self.assertEqual(replay(p,c,produce(p,c)).verdict,"PASS")

    def test_tamper_and_admission(self):
        p=ProgramIR(2,(Operation("h",(0,)),Operation("cx",(0,1))))
        c=claim(Observable.from_label("IZ"),Observable.from_label("XX"))
        raw=produce(p,c)
        self.assertEqual(replay(p,c,raw).verdict,"PASS")
        for key,val in (("width",True),("verdict","FAIL"),("trace",[]),("program_digest","0"*64),("schema","other")):
            changed=json.loads(raw);changed[key]=val
            self.assertEqual(replay(p,c,canonical(changed)).status,"invalid")
        changed=json.loads(raw);changed["trace"][0][2]^=1
        self.assertEqual(replay(p,c,canonical(changed)).status,"invalid")
        changed=json.loads(raw);changed["trace"][0][2]=False
        self.assertEqual(replay(p,c,canonical(changed)).status,"invalid")
        self.assertEqual(replay(p,c,raw+b" ").status,"invalid")
        self.assertEqual(replay(p,c,b'{"a":0,"a":1}').status,"invalid")
        self.assertEqual(replay(p,Claim("other","transition",c.after,c.before),raw).status,"invalid")
        q=p.then(ProgramIR(2,(Operation("t",(0,)),)))
        self.assertIsNone(produce(q,c))
        self.assertEqual(replay(q,c,raw).status,"unavailable")
        self.assertIsNone(produce(p,c,max_work=1))

if __name__=="__main__":unittest.main()

import random
import unittest
from dataclasses import replace
from fractions import Fraction as F
from research.qcontract_v0.models import ProgramIR,Operation
from research.qcontract_v0.reference_backend import run
from research.qcontract_v0.checked_rewrite import compile_cancel,replay
from research.qcontract_v0.approximate_bounds import Interval,compose_operator_error

class RewriteTests(unittest.TestCase):
    def test_nested_and_tamper(self):
        p=ProgramIR(2,(Operation("h",(0,)),Operation("t",(1,)),Operation("tdg",(1,)),Operation("h",(0,)),Operation("cx",(0,1))))
        q,e=compile_cancel(p)
        self.assertEqual(q.operations,(Operation("cx",(0,1)),))
        self.assertEqual(replay(p,q,e),"valid")
        self.assertEqual(replay(p,q,e,max_work=1),"exhausted")
        self.assertEqual(replay(p,q,replace(e,source_digest="0"*64)),"invalid")
        self.assertEqual(replay(p,q,replace(e,removed=((0,3),(1,2)))),"invalid")
        self.assertEqual(replay(p,q,replace(e,removed=((1,2),(1,2)))),"invalid")
        self.assertEqual(replay(p,q,replace(e,removed=((True,2),))),"invalid")
        wrong=ProgramIR(2,(Operation("cx",(1,0)),))
        self.assertEqual(replay(p,wrong,replace(e,target_digest=wrong.digest)),"invalid")
    def test_strict_columns(self):
        rng=random.Random(571)
        for _ in range(60):
            ops=[]
            for _ in range(12):
                g=rng.choice(("h","s","sdg","x","z","cx","t","tdg"))
                op=Operation(g,tuple(rng.sample(range(3),2 if g=="cx" else 1)))
                ops.append(op)
                if rng.randrange(3)==0:ops.extend(ProgramIR(3,(op,)).adjoint().operations)
            p=ProgramIR(3,tuple(ops));q,e=compile_cancel(p)
            self.assertEqual(replay(p,q,e),"valid")
            for basis in range(8):
                init=ProgramIR(3,tuple(Operation("x",(i,)) for i in range(3) if basis&(1<<i)))
                a=run(init.then(p)).amplitudes;b=run(init.then(q)).amplitudes
                for x,y in zip(a,b):self.assertAlmostEqual(x,y,places=11)
    def test_no_rewrite_wrong_wires(self):
        p=ProgramIR(2,(Operation("cx",(0,1)),Operation("cx",(1,0))))
        q,e=compile_cancel(p)
        self.assertEqual(q,p)
        self.assertEqual(e.removed,())

class BoundTests(unittest.TestCase):
    def test_classification(self):
        a=Interval(F(1,10),F(1,5))
        self.assertEqual(a.classify(F(1,5)),"PASS")
        self.assertEqual(a.classify(F(1,10)),"INCONCLUSIVE")
        self.assertEqual(a.classify(F(1,20)),"FAIL")
        b=compose_operator_error(a,Interval(F(0),F(1,3)))
        self.assertEqual(b,Interval(F(0),F(8,15)))
        self.assertEqual(b.classify(F(1,2)),"INCONCLUSIVE")
        for lower,upper in ((F(2),F(1)),(F(-1),F(1)),(0.0,F(1)),(True,F(1))):
            with self.assertRaises(ValueError):Interval(lower,upper)
if __name__=="__main__":unittest.main()

import random,unittest
from dataclasses import replace
from research.qcontract_v0.models import ProgramIR,Operation,Observable
from research.qcontract_v0.authoring_pilot import Circuit
from research.qcontract_v0.clean_modules import Module,verify_clean,replay_clean
from research.qcontract_v0.reference_backend import run

class CleanModuleTests(unittest.TestCase):
    def test_clean_subspace_not_zero_input(self):
        p=Circuit(3).cx(0,1).cx(1,2).cx(0,1).snapshot()
        m=Module(p,(1,))
        self.assertEqual(verify_clean(m).status,"PASS")
        self.assertEqual(replay_clean(m,verify_clean(m)),"valid")
        dirty=Module(Circuit(3).cx(0,1).snapshot(),(1,))
        self.assertEqual(verify_clean(dirty).status,"FAIL")
        self.assertEqual(replay_clean(dirty,verify_clean(dirty)),"valid")
        # Reversible linear transformation of two clean wires need not
        # preserve each Z separately; it preserves their joint subspace.
        two=Module(Circuit(3).cx(1,2).snapshot(),(1,2))
        self.assertEqual(verify_clean(two).status,"PASS")
        self.assertEqual(verify_clean(m.embed(1024,(17,1023,0)).repeat(3)).status,"PASS")
        self.assertEqual(verify_clean(m,max_work=1).status,"INCONCLUSIVE")
        self.assertEqual(replay_clean(m,verify_clean(m),max_work=1),"exhausted")
        self.assertEqual(replay_clean(m,replace(verify_clean(m),status="FAIL")),"invalid")
        self.assertEqual(verify_clean(Module(Circuit(2).t(0).snapshot(),(1,))).status,"UNSUPPORTED")
        for bad in ((True,), (1,1), (2,1), (3,)):
            with self.assertRaises(ValueError):Module(p,bad)
        with self.assertRaises(ValueError):m.embed(3,(0,0,2))
        with self.assertRaises(ValueError):m.repeat(True)
    def test_dense_all_clean_input_columns(self):
        rng=random.Random(20261130)
        for _ in range(120):
            n=3
            clean=rng.choice(((1,),(0,2),(0,1,2)))
            mask=sum(1<<w for w in clean)
            ops=[]
            for _ in range(rng.randrange(1,20)):
                g=rng.choice(("h","s","sdg","x","z","cx"))
                ops.append(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))))
            p=ProgramIR(n,tuple(ops));m=Module(p,clean)
            expected=True
            for j in range(1<<n):
                if j&mask:continue
                init=ProgramIR(n,tuple(Operation("x",(i,)) for i in range(n) if j&(1<<i)))
                state=run(init.then(p)).amplitudes
                if any(abs(a)>1e-10 for k,a in enumerate(state) if k&mask):expected=False
            report=verify_clean(m)
            self.assertEqual(report.status,"PASS" if expected else "FAIL")
            self.assertEqual(replay_clean(m,report),"valid")
if __name__=="__main__":unittest.main()

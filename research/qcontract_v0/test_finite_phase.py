import cmath,math,unittest
from research.qcontract_v0.models import ProgramIR,Operation
from research.qcontract_v0.reference_backend import run
from research.qcontract_v0.finite_phase import phase,controlled_phase
class PhaseTests(unittest.TestCase):
    def test_all_columns(self):
        for k in range(-8,9):
            for w in (0,1):
                p=phase(2,w,k)
                for j in range(4):
                    init=ProgramIR(2,tuple(Operation("x",(i,)) for i in range(2) if j&(1<<i)))
                    actual=run(init.then(p)).amplitudes
                    target=cmath.exp(1j*math.pi*k/4) if j&(1<<w) else 1
                    self.assertAlmostEqual(actual[j],target,places=11)
                    self.assertTrue(all(abs(a)<1e-12 for i,a in enumerate(actual) if i!=j))
            if k%2==0:
                for c,t in ((0,1),(1,0)):
                    p=controlled_phase(2,c,t,k)
                    for j in range(4):
                        init=ProgramIR(2,tuple(Operation("x",(i,)) for i in range(2) if j&(1<<i)))
                        actual=run(init.then(p)).amplitudes
                        target=cmath.exp(1j*math.pi*k/4) if j==3 else 1
                        self.assertAlmostEqual(actual[j],target,places=11)
                        self.assertTrue(all(abs(a)<1e-12 for i,a in enumerate(actual) if i!=j))
    def test_reject(self):
        for k in (True,0.25,2**32):
            with self.assertRaises(ValueError):phase(2,0,k)
        with self.assertRaises(ValueError):controlled_phase(2,0,1,1)
        with self.assertRaises(ValueError):controlled_phase(2,0,0,2)
if __name__=="__main__":unittest.main()

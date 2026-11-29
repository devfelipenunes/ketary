import unittest
import math
from research.qcontract_v0.models import Operation, ProgramIR, Observable
from research.qcontract_v0.reference_backend import run

def circuit(n,*ops):
    return ProgramIR(n,tuple(Operation(g,tuple(w)) for g,*w in ops))

class BackendTests(unittest.TestCase):
    def test_bell(self):
        p=circuit(2,("h",0),("cx",0,1))
        r=run(p)
        self.assertEqual(r.program_digest,p.digest)
        for actual,expected in zip(r.probabilities(),(.5,0,0,.5)):
            self.assertAlmostEqual(actual,expected)
        for label,want in (("XX",1),("ZZ",1),("YY",-1),("ZI",0)):
            self.assertAlmostEqual(r.expectation(Observable.from_label(label)),want)
        a=r.sample(1000,seed=12)
        self.assertEqual(a,r.sample(1000,seed=12))
        self.assertEqual(set(a),{"00","11"})
        self.assertEqual(sum(a.values()),1000)
    def test_phases(self):
        h=1/math.sqrt(2)
        for gate,phase in (("s",1j),("sdg",-1j),("z",-1),("t",complex(h,h)),("tdg",complex(h,-h))):
            with self.subTest(gate=gate):
                r=run(circuit(1,("h",0),(gate,0)))
                self.assertAlmostEqual(r.amplitudes[0],h)
                self.assertAlmostEqual(r.amplitudes[1],phase*h)
        self.assertAlmostEqual(run(circuit(1,("h",0),("s",0))).expectation(Observable.from_label("Y")),1)
    def test_wire_order(self):
        self.assertEqual(run(circuit(3,("x",0),("cx",0,2))).sample(10,seed=1),{"101":10})
        self.assertEqual(run(circuit(3,("x",2))).sample(10,seed=1),{"100":10})
    def test_adjoint(self):
        p=circuit(3,("h",0),("cx",0,2),("s",1),("t",2),("x",1),("tdg",0))
        r=run(p.then(p.adjoint()))
        self.assertAlmostEqual(r.amplitudes[0],1)
        self.assertTrue(all(abs(a)<1e-12 for a in r.amplitudes[1:]))
    def test_bounds(self):
        with self.assertRaises(ValueError): run(ProgramIR(13))
        r=run(ProgramIR(1))
        with self.assertRaises(ValueError): r.sample(True,seed=1)
        with self.assertRaises(ValueError): r.expectation(Observable.from_label("IZ"))
        with self.assertRaises(ValueError): r.sample(2,seed=True)
        with self.assertRaises(ValueError): run(ProgramIR(12,(Operation("h",(0,)),)*1000))

if __name__=="__main__":
    unittest.main()

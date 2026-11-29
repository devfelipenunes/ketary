import unittest
from research.qcontract_v0.models import ProgramIR, Operation, Observable
from research.qcontract_v0.bridge import pack
from research.qcontract_v0.sparse_backend import run_sparse, ResourceLimit


def ghz(n):
    return ProgramIR(n,(Operation("h",(0,)),)+tuple(Operation("cx",(0,i)) for i in range(1,n)))


class SparseTests(unittest.TestCase):
    def test_wide_ghz(self):
        for n in (64,128,256,512,1024):
            with self.subTest(n=n):
                p=ghz(n)
                self.assertEqual(ProgramIR.from_json(p.to_json()),p)
                r=run_sparse(p)
                self.assertEqual(r.peak_support,2)
                self.assertEqual(tuple(i for i,_ in r.amplitudes),(0,(1<<n)-1))
                self.assertAlmostEqual(r.expectation(Observable.from_label("X"*n)),1)
                self.assertAlmostEqual(r.expectation(Observable.from_label("Z"+"I"*(n-2)+"Z")),1)
                self.assertEqual(set(r.sample(100,seed=7)),{"0"*n,"1"*n})
                phase=run_sparse(p.then(ProgramIR(n,(Operation("t",(n-1,)),))))
                self.assertAlmostEqual(phase.expectation(Observable.from_label("X"*n)),2**-.5)
                self.assertEqual(phase.peak_support,2)
    def test_wide_basis(self):
        p=ProgramIR(1024,(Operation("x",(1023,)),Operation("cx",(1023,0))))
        r=run_sparse(p)
        self.assertEqual(r.sample(10,seed=1),{"1"+"0"*1022+"1":10})
        self.assertEqual(r.peak_support,1)
        with self.assertRaises(ValueError): pack(p)
        with self.assertRaises(ValueError): ProgramIR(1025)
        self.assertEqual(pack(ProgramIR(64,(Operation("x",(63,)),))),bytes((3,63,0)))
    def test_adjoint_and_phases(self):
        p=ProgramIR(3,tuple(Operation(g,w) for g,w in (
            ("h",(0,)),("s",(0,)),("cx",(0,2)),("t",(2,)),
            ("x",(1,)),("tdg",(0,)),("sdg",(2,)),("z",(1,)))))
        result=run_sparse(p.then(p.adjoint()))
        self.assertAlmostEqual(dict(result.amplitudes)[0],1)
        self.assertTrue(all(abs(v)<1e-12 for i,v in result.amplitudes if i))
    def test_resource_rejection(self):
        p=ProgramIR(32,tuple(Operation("h",(i,)) for i in range(17)))
        with self.assertRaises(ResourceLimit): run_sparse(p)
        with self.assertRaises(ResourceLimit): run_sparse(ghz(64),max_work=10)
        with self.assertRaises(ResourceLimit): run_sparse(ghz(64),max_support=1)
        with self.assertRaises(ValueError): run_sparse(ghz(64),max_support=True)
    def test_small_independent_dense_oracle(self):
        # Explicit matrices in little-endian order, independent of sparse indexing.
        import cmath
        from random import Random
        h=2**-.5
        mats={"h":((h,h),(h,-h)),"x":((0,1),(1,0)),
              "s":((1,0),(0,1j)),"sdg":((1,0),(0,-1j)),
              "t":((1,0),(0,cmath.exp(1j*cmath.pi/4))),
              "tdg":((1,0),(0,cmath.exp(-1j*cmath.pi/4))),"z":((1,0),(0,-1))}
        rng=Random(20261129)
        for _ in range(32):
            ops=[]
            state=[1+0j]+[0j]*15
            for _ in range(24):
                gate=rng.choice(tuple(mats)+("cx",))
                w=tuple(rng.sample(range(4),2 if gate=="cx" else 1))
                ops.append(Operation(gate,w))
                out=[0j]*16
                for i in range(16):
                    for j in range(16):
                        if gate=="cx":
                            v=int(i==(j^(1<<w[1]) if j&(1<<w[0]) else j))
                        else:
                            a=1<<w[0]
                            v=mats[gate][int(bool(i&a))][int(bool(j&a))] if i&~a==j&~a else 0
                        out[i]+=v*state[j]
                state=out
            got=dict(run_sparse(ProgramIR(4,tuple(ops))).amplitudes)
            for i,v in enumerate(state):
                self.assertAlmostEqual(got.get(i,0j),v,places=11)


if __name__=="__main__":
    unittest.main()

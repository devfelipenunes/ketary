import unittest, itertools, random
from research.qcontract_v0.models import ProgramIR,Operation,Observable
from research.qcontract_v0.wide_clifford import image,transition,state_eigen

def matmul(a,b):
    return [[sum(x*y for x,y in zip(row,col)) for col in zip(*b)] for row in a]

def adj(a):
    return [[x.conjugate() for x in col] for col in zip(*a)]

def pauli(o):
    axes={"I":((1,0),(0,1)),"X":((0,1),(1,0)),"Y":((0,-1j),(1j,0)),"Z":((1,0),(0,-1))}
    a=[]
    for w in range(o.width):
        a.append(axes[("I","X","Z","Y")[((o.x>>w)&1)+2*((o.z>>w)&1)]])
    result=[]
    for i in range(1<<o.width):
        row=[]
        for j in range(1<<o.width):
            v=(-1)**o.sign
            for w,m in enumerate(a):v*=m[(i>>w)&1][(j>>w)&1]
            row.append(v)
        result.append(row)
    return result

def gate_matrix(op,n):
    h=2**-.5
    gates={"h":((h,h),(h,-h)),"s":((1,0),(0,1j)),"sdg":((1,0),(0,-1j)),
           "x":((0,1),(1,0)),"z":((1,0),(0,-1))}
    a=1<<op.wires[0]
    if op.gate=="cx":
        b=1<<op.wires[1]
        return [[int(i==(j^b if j&a else j)) for j in range(1<<n)] for i in range(1<<n)]
    m=gates[op.gate]
    return [[m[int(bool(i&a))][int(bool(j&a))] if i&~a==j&~a else 0 for j in range(1<<n)] for i in range(1<<n)]

class CliffordTests(unittest.TestCase):
    def assert_image(self,p,o):
        n=p.width
        m=[[int(i==j) for j in range(1<<n)] for i in range(1<<n)]
        for op in p.operations:m=matmul(gate_matrix(op,n),m)
        target=matmul(matmul(adj(m),pauli(o)),m)
        actual=pauli(image(p,o).image)
        for a,b in zip(actual,target):
            for x,y in zip(a,b):self.assertAlmostEqual(x,y,places=10)
    def test_single_gate_exhaustive(self):
        for g in ("h","s","sdg","x","z","cx"):
            p=ProgramIR(2,(Operation(g,(0,1) if g=="cx" else (0,)),))
            for x,z,s in itertools.product(range(4),range(4),range(2)):
                self.assert_image(p,Observable(2,x,z,s))
    def test_random_small(self):
        rng=random.Random(570)
        for _ in range(80):
            ops=[]
            for _ in range(16):
                g=rng.choice(("h","s","sdg","x","z","cx"))
                ops.append(Operation(g,tuple(rng.sample(range(3),2 if g=="cx" else 1))))
            self.assert_image(ProgramIR(3,tuple(ops)),Observable(3,rng.randrange(8),rng.randrange(8),rng.randrange(2)))
    def test_wide(self):
        for n in (64,128,256,512,1024):
            p=ProgramIR(n,(Operation("h",(0,)),)+tuple(Operation("cx",(0,i)) for i in range(1,n)))
            allx=Observable(n,(1<<n)-1,0)
            z0=Observable(n,0,1)
            self.assertEqual(transition(p,z0,allx).status,"PASS")
            self.assertEqual(state_eigen(p,allx).status,"PASS")
            self.assertEqual(state_eigen(p,Observable(n,0,1|(1<<(n-1)))).status,"PASS")
            self.assertEqual(transition(p,Observable(n,0,1,1),allx).status,"FAIL")
            self.assertEqual(transition(p,z0,allx,max_work=1).status,"INCONCLUSIVE")
            self.assertEqual(image(p.then(ProgramIR(n,(Operation("t",(0,)),))),allx).status,"UNSUPPORTED")
            self.assertEqual(len(transition(p,z0,allx,certificate=True).trace),n)
            inv=p.then(p.adjoint())
            self.assertEqual(transition(inv,allx,allx).status,"PASS")

if __name__=="__main__":unittest.main()

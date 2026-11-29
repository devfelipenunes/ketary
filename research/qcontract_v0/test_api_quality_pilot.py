import itertools
import random
import unittest
from research.qcontract_v0.models import Observable, Operation, ProgramIR
from research.qcontract_v0.contracts import ContractIR
from research.qcontract_v0.authoring_pilot import Circuit, state_eigen, transition, resources, ResourceLimits
from research.qcontract_v0.quality_pilot import analyze

def obs(label):
    return Observable.from_label(label)

def plan(*labels):
    return ContractIR(len(labels[0].lstrip("-")),tuple(state_eigen(str(i),observable=obs(l)) for i,l in enumerate(labels)))

def independent_matrix(label):
    sign=-1 if label.startswith("-") else 1
    word=label.lstrip("-")
    basis={"I":((1,0),(0,1)),"X":((0,1),(1,0)),
           "Y":((0,-1j),(1j,0)),"Z":((1,0),(0,-1))}
    n=1<<len(word)
    def entry(i,j):
        result=sign
        for k,ch in enumerate(reversed(word)):
            result*=basis[ch][(i>>k)&1][(j>>k)&1]
        return result
    return [[entry(i,j) for j in range(n)] for i in range(n)]

def independent_dimension(labels):
    # Independent dense-matrix oracle: common eigenspace equals kernel
    # of sum of positive semidefinite matrices I-P_j.
    size=1<<len(labels[0].lstrip("-"))
    matrix=[[0j]*size for _ in range(size)]
    for label in labels:
        a=independent_matrix(label)
        for i in range(size):
            for j in range(size):
                matrix[i][j]+=int(i==j)-a[i][j]
    rank=0
    for col in range(size):
        pivot=next((i for i in range(rank,size) if abs(matrix[i][col])>1e-8),None)
        if pivot is None: continue
        matrix[rank],matrix[pivot]=matrix[pivot],matrix[rank]
        p=matrix[rank][col]
        matrix[rank]=[v/p for v in matrix[rank]]
        for i in range(rank+1,size):
            p=matrix[i][col]
            matrix[i]=[a-p*b for a,b in zip(matrix[i],matrix[rank])]
        rank+=1
    return size-rank

class AuthoringTests(unittest.TestCase):
    def test_snapshot_and_mapping(self):
        c=Circuit(3).h(0).cx(0,2)
        p=c.snapshot()
        c.t(1)
        self.assertEqual(p,ProgramIR(3,(Operation("h",(0,)),Operation("cx",(0,2)))))
        block=Circuit(2).h(0).cx(0,1).snapshot()
        c.extend(block,wires=(2,1))
        self.assertEqual(c.snapshot().operations[-2:],(Operation("h",(2,)),Operation("cx",(2,1))))
        before=c.snapshot()
        for wires in ((0,0),(0,3),(0,True),(0,)):
            with self.assertRaises(ValueError): c.extend(block,wires=wires)
            self.assertEqual(c.snapshot(),before)
        with self.assertRaises(ValueError): c.cx(2,2)
        self.assertEqual(c.snapshot(),before)
        claim=transition("flip",before=obs("Z"),after=obs("-Z"))
        self.assertEqual(claim.before,obs("Z"))

    def test_resources(self):
        p=Circuit(4).h(0).h(1).cx(0,2).t(1).tdg(3).cx(2,3).snapshot()
        r=resources(p)
        self.assertEqual((r.width,r.gates,r.t_count,r.two_qubit_gates,r.depth),(4,6,2,2,3))
        self.assertEqual(ResourceLimits(max_depth=3,max_t_count=2).violations(p),())
        self.assertEqual(ResourceLimits(max_depth=2,max_t_count=1).violations(p),("t_count","depth"))
        with self.assertRaises(ValueError): ResourceLimits(max_depth=True)

    def test_depth_independent_dependency_graph(self):
        rng=random.Random(20261129)
        for _ in range(80):
            c=Circuit(4)
            for _ in range(rng.randrange(40)):
                if rng.randrange(3)==0: c.cx(*rng.sample(range(4),2))
                else: c.append(rng.choice(("h","s","t","tdg","x")),rng.randrange(4))
            p=c.snapshot()
            levels=[]
            for i,op in enumerate(p.operations):
                levels.append(1+max((levels[j] for j in range(i) if set(op.wires)&set(p.operations[j].wires)),default=0))
            self.assertEqual(resources(p).depth,max(levels,default=0))

class QualityTests(unittest.TestCase):
    def test_signed_constraints(self):
        q=analyze(plan("XX","ZZ","-YY"))
        self.assertTrue(q.consistent)
        self.assertEqual((q.rank,q.dimension,q.redundant),(2,1,("2",)))
        for labels in (("XX","ZZ","YY"),("X","Z"),("Z","-Z"),("-II",)):
            q=analyze(plan(*labels))
            self.assertFalse(q.consistent)
            self.assertEqual(q.dimension,0)
            self.assertTrue(q.conflict)
        self.assertEqual(analyze(plan("II","ZI")).dimension,2)
        with self.assertRaises(ValueError): analyze(ContractIR(1,(transition("a",before=obs("X"),after=obs("X")),)))

    def test_dense_oracle(self):
        rng=random.Random(20261129)
        for width in (1,2,3):
            words=["".join(w) for w in itertools.product("IXYZ",repeat=width)]
            for _ in range(80):
                labels=tuple(rng.choice(("", "-"))+rng.choice(words) for _ in range(rng.randint(1,7)))
                actual=analyze(plan(*labels))
                expected=independent_dimension(labels)
                self.assertEqual(actual.dimension,expected,labels)
                self.assertEqual(actual.consistent,expected>0,labels)

if __name__=="__main__":
    unittest.main()

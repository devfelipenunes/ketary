import unittest
from random import Random
from research.qcontract_v0.models import ProgramIR,Operation,Observable
from research.qcontract_v0.contracts import Claim
from research.qcontract_v0.portable_clifford import produce
from research.qcontract_v0.wide_clifford import image,transition
from research.qcontract_v0.composed_evidence import compose

def p(n,*ops):return ProgramIR(n,tuple(Operation(g,tuple(w)) for g,*w in ops))
def c(name,before,after):return Claim(name,"transition",after,before)

class CompositionTests(unittest.TestCase):
    def test_simple(self):
        u=p(1,("h",0));v=p(1,("s",0))
        x,y,z,m=map(Observable.from_label,("X","Y","Z","-Y"))
        a=c("a",z,x);b=c("b",x,y)
        ar,br=produce(u,a),produce(v,b)
        r=compose(u,a,ar,v,b,br)
        self.assertEqual((r.status,r.checked_steps),("valid",2))
        self.assertEqual(r.claim.before,z)
        self.assertEqual(r.claim.after,y)
        self.assertEqual(transition(r.program,z,y).status,"PASS")
        wrong=c("wrong",x,m)
        self.assertEqual(compose(u,a,ar,v,wrong,produce(v,wrong)).status,"invalid")
        bad=c("bad",z,y)
        self.assertEqual(compose(u,a,ar,v,bad,produce(v,bad)).status,"invalid")
        self.assertEqual(compose(u,a,b"bad",v,b,br).status,"invalid")
        self.assertEqual(compose(u,a,ar,v,b,br,max_work=1).status,"exhausted")
    def test_random(self):
        rng=Random(581)
        for n in (4,64,1024):
            for _ in range(24):
                def make():
                    ops=[]
                    for _ in range(24):
                        g=rng.choice(("h","s","sdg","x","z","cx"))
                        ops.append(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))))
                    return ProgramIR(n,tuple(ops))
                u,v=make(),make()
                after=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2))
                mid=image(v,after).image
                before=image(u,mid).image
                a,b=c("left",before,mid),c("right",mid,after)
                r=compose(u,a,produce(u,a),v,b,produce(v,b))
                self.assertEqual((r.status,r.checked_steps),("valid",48))
                self.assertEqual(transition(r.program,before,after).status,"PASS")
                m=Observable(n,mid.x,mid.z,mid.sign^1)
                bad=c("bad",m,after)
                self.assertEqual(compose(u,a,produce(u,a),v,bad,produce(v,bad)).status,"invalid")
if __name__=="__main__":unittest.main()

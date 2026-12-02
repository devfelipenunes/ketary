"""Exact sparse phase parity against the pre-optimization interpreter."""
import math,random
import pytest
from qcontract import Circuit,ExecutionPolicy,Observable
from qcontract.execution_policy import execute
from qcontract.sparse_backend import ResourceLimit

def reference(p,max_support=65536,max_work=4000000):
    h=1/math.sqrt(2)
    phases={"s":1j,"sdg":-1j,"z":-1,"t":complex(h,h),"tdg":complex(h,-h)}
    state={0:1+0j};work=0;peak=1
    for op in p.operations:
        cost=len(state)*(2 if op.gate=="h" else 1)
        if cost>max_work-work:raise ResourceLimit("logical work exhausted")
        work+=cost;a=1<<op.wires[0]
        if op.gate=="h":
            pairs={i&~a for i in state}
            if 2*len(pairs)>max_support:raise ResourceLimit("support cap")
            out={}
            for i in pairs:
                x,y=state.get(i,0j),state.get(i|a,0j)
                u,v=(x+y)*h,(x-y)*h
                if u!=0:out[i]=u
                if v!=0:out[i|a]=v
            state=out
        elif op.gate=="cx":
            b=1<<op.wires[1]
            state={i^b if i&a else i:v for i,v in state.items()}
        elif op.gate=="x":
            state={i^a:v for i,v in state.items()}
        else:
            p0=phases[op.gate]
            state={i:v*p0 if i&a else v for i,v in state.items()}
        peak=max(peak,len(state))
    return tuple(sorted(state.items())),work,peak

@pytest.mark.parametrize("n",[2,4,8,12,32,64])
@pytest.mark.parametrize("seed",[17,31])
def test_sparse_phase_and_mixed_exact(n,seed):
    rng=random.Random(seed+n);c=Circuit(n)
    for i in range(min(n,6)):c.h(i)
    for _ in range(64):
        a,b=rng.sample(range(n),2)
        c.append(rng.choice(("s","sdg","z","t","tdg")),a).cx(a,b)
        if rng.randrange(2):c.x(b)
    c.h(0).h(0)
    p=c.snapshot();r,u=execute(p,ExecutionPolicy(backend="sparse"))
    amplitudes,work,peak=reference(p)
    assert [(i,a.real.hex(),a.imag.hex()) for i,a in r.amplitudes]==[(i,a.real.hex(),a.imag.hex()) for i,a in amplitudes]
    assert (r.work,r.peak_support,u.work,u.peak_support)==(work,peak,work,peak)
    assert r.program_digest==p.digest

def test_sparse_phase_budget_unchanged():
    p=Circuit(2).h(0).t(0).z(1).snapshot()
    for limits in (dict(max_work=3),dict(max_support=1)):
        with pytest.raises(ResourceLimit):reference(p,**limits)
        with pytest.raises(ResourceLimit):execute(p,ExecutionPolicy(backend="sparse",**limits))

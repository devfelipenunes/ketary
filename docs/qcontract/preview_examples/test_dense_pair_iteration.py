import math,random
import pytest
from qcontract import Circuit,ExecutionPolicy
from qcontract.execution_policy import execute
from qcontract.sparse_backend import ResourceLimit
def original(p):
    size=1<<p.width;s=[0j]*size;s[0]=1+0j;h=1/math.sqrt(2)
    phase={"s":1j,"sdg":-1j,"z":-1,"t":complex(h,h),"tdg":complex(h,-h)}
    for op in p.operations:
        a=1<<op.wires[0]
        if op.gate=="cx":
            b=1<<op.wires[1]
            for i in range(size):
                if i&a and not i&b:
                    j=i|b;s[i],s[j]=s[j],s[i]
        elif op.gate in ("h","x"):
            for i in range(size):
                if not i&a:
                    j=i|a;x,y=s[i],s[j]
                    s[i],s[j]=((x+y)*h,(x-y)*h) if op.gate=="h" else (y,x)
        else:
            for i in range(size):
                if i&a:s[i]*=phase[op.gate]
    return tuple(s)
@pytest.mark.parametrize("n",[1,2,3,4,6,8,10,12])
@pytest.mark.parametrize("seed",[17,31])
def test_dense_exact_amplitude_parity(n,seed):
    rng=random.Random(seed);c=Circuit(n)
    for i in range(n):c.h(i)
    for gate in ("h","x","s","sdg","z","t","tdg"):
        for i in range(n):c.append(gate,i)
    for a in range(n):
        for b in range(n):
            if a!=b:c.cx(a,b)
    for _ in range(32):c.append(rng.choice(("h","x","s","sdg","z","t","tdg")),rng.randrange(n))
    p=c.snapshot();r,u=execute(p,ExecutionPolicy(backend="dense"))
    assert r.amplitudes==original(p)
    assert r.program_digest==p.digest and u.work==len(p.operations)*(1<<n) and u.peak_support==(1<<n)
def test_dense_limits_unchanged():
    p=Circuit(2).h(0).cx(0,1).snapshot()
    for policy in (ExecutionPolicy(backend="dense",max_work=7),ExecutionPolicy(backend="dense",max_support=3)):
        with pytest.raises(ResourceLimit):execute(p,policy)
    with pytest.raises(ResourceLimit):execute(Circuit(13).snapshot(),ExecutionPolicy(backend="dense"))

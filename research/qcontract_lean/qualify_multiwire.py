"""F10/F12 exact installed-wheel research diagnostics; not a Python proof."""
import itertools
import json
import pathlib
import sys
from qcontract.models import Observable,Operation,ProgramIR
from qcontract.contracts import Claim
from qcontract.wide_clifford import image
from qcontract.structured_t import structured_transition,replay_structured

# Cyclotomic ring Z[w]/(w^4+1), w=exp(i*pi/4). Hadamard is
# unnormalized: the common nonzero scalar cancels in U A = B U.
ZERO=(0,0,0,0);ONE=(1,0,0,0)
def plus(a,b):return tuple(x+y for x,y in zip(a,b))
def neg(a):return tuple(-x for x in a)
def phase(a,k):
    out=[0]*4
    for j,x in enumerate(a):
        q,r=divmod(j+k,4)
        out[r]+=(-1 if q%2 else 1)*x
    return tuple(out)
def pauli(v,x,z,s):
    return tuple(phase(v[b^x],2*(x&z).bit_count()+4*s+4*((b^x)&z).bit_count()) for b in range(len(v)))
def gate(v,op):
    g=op.gate;i=op.wires[0];a=1<<i
    def at(k):
        if g=="h":
            lo=v[k&~a];hi=v[k|a]
            return plus(lo,neg(hi)) if k&a else plus(lo,hi)
        if g=="x":return v[k^a]
        if g=="z":return neg(v[k]) if k&a else v[k]
        if g=="cx":return v[k^(1<<op.wires[1])] if k&a else v[k]
        power={"s":2,"sdg":-2,"t":1,"tdg":-1}[g]
        return phase(v[k],power) if k&a else v[k]
    return tuple(at(k) for k in range(len(v)))
def circuit(v,ops):
    for op in ops:v=gate(v,op)
    return v
def exact_transition(n,ops,before,after):
    for k in range(1<<n):
        v=tuple(ONE if j==k else ZERO for j in range(1<<n))
        if circuit(pauli(v,*before),ops)!=pauli(circuit(v,ops),*after):return False
    return True
def t_cases():
    counts={"cases":0,"pass":0,"fail":0,"unsupported":0,"budget":0,"basis_columns_max":0}
    for n in (2,3,4):
        pfx=(Operation("h",(0,)),Operation("cx",(0,n-1)))
        sfx=(Operation("sdg",(n-1,)),Operation("h",(n-1,)),Operation("cx",(n-1,0)))
        for k,l in itertools.product(range(8),repeat=2):
            # Nonempty contiguous block, including a cancelling T,Tdg pair.
            block=(Operation("t",(0,)),)*k+(Operation("tdg",(n-1,)),)*l
            if not block:block=(Operation("t",(0,)),Operation("tdg",(0,)))
            ops=pfx+block+sfx;p=ProgramIR(n,ops)
            # Construct candidate before masks using the even-residue surrogate.
            # The independent cyclotomic oracle determines the actual verdict.
            surrogate=pfx+(Operation("s",(0,)),)*(k//2)+(Operation("s",(n-1,)),)*(((-l)%8)//2)+sfx
            for x,z,s in ((0,0,0),(1,0,0),(0,1,1),(1<<(n-1),0,1),(0,1<<(n-1),0),(2**n-1,2**n-1,0)):
                after=Observable(n,x,z,s)
                guessed=image(ProgramIR(n,surrogate),after).image.mask_for(n)
                for before in (guessed,(guessed[0],guessed[1],guessed[2]^1)):
                    claim=Claim("multiwire","transition",after,Observable(n,*before))
                    want="PASS" if exact_transition(n,ops,before,(x,z,s)) else "FAIL"
                    got=structured_transition(p,claim);replayed=replay_structured(p,claim)
                    assert got.status==replayed.status==want,(n,k,l,before,(x,z,s),got,replayed,want)
                    counts["cases"]+=1;counts[want.lower()]+=1
        for ops in (pfx+sfx,(Operation("t",(0,)),Operation("h",(0,)),Operation("tdg",(n-1,)))):
            p=ProgramIR(n,ops);a=Observable(n,0,0,0);claim=Claim("unsupported","transition",a,a)
            assert structured_transition(p,claim).status==replay_structured(p,claim).status=="UNSUPPORTED"
            counts["unsupported"]+=1
        p=ProgramIR(n,(Operation("t",(0,)),));a=Observable(n,0,0,0);claim=Claim("budget","transition",a,a)
        assert structured_transition(p,claim,max_work=1).status==replay_structured(p,claim,max_work=1).status=="INCONCLUSIVE"
        counts["budget"]+=1
    return counts
def packed_cases(log):
    ncases=0;nstates=0;seen=[]
    for line in pathlib.Path(log).read_text().splitlines():
        if not line.startswith("PACKED_ROW,"):continue
        _,n,names,x,z,s,u,v,t,trace=line.split(",",9)
        n=int(n);start=tuple(map(int,(x,z,s)));goal=tuple(map(int,(u,v,t)))
        ops=[]
        for name in names.split(";"):
            g,*w=name.split(":");ops.append(Operation(g,tuple(map(int,w))))
        p=ProgramIR(n,tuple(reversed(ops)));r=image(p,Observable(n,*start),certificate=True)
        expected=[tuple(map(int,row.split(","))) for row in trace.split(";")]
        assert r.status=="PASS" and r.image.mask_for(n)==goal
        assert [a.mask_for(n) for a in r.trace]==expected
        seen.append((n,start));ncases+=1;nstates+=len(expected)
    expected=[(n,((seed*17+2**(n-1))%(2**n),(seed*23+2**(n-1))%(2**n),seed%2)) for n in (1,3,8,64,128,1024) for seed in (0,1,2,3,5,7,11,19)]
    assert seen==expected and nstates==320
    return {"cases":ncases,"trace_states":nstates}
if __name__=="__main__":
    task=sys.argv[1]
    result=t_cases() if task=="multiwire" else packed_cases(sys.argv[2])
    pathlib.Path("lean-"+task+"-diagnostic.json").write_text(json.dumps(result,indent=2))
    print(result)

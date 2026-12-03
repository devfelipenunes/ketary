"""Compare Lean's typed certificate fixtures with the installed core wheel.

Separate exact small Gaussian-integer matrix oracle (unnormalized H).
No proof of Python implementation or JSON decoding is asserted.
"""
import itertools
import json
import pathlib
import sys
from qcontract.models import Observable, Operation, ProgramIR
from qcontract.wide_clifford import image, transition

GATES=("h","s","sdg","x","z","cx")
SEQUENCES=((),("h",),("s",),("sdg",),("x",),("z",),("cx",),
           ("h","s"),("s","h"),("cx","h","cx"),("s","sdg","cx","x"),
           ("h","cx","s","z","sdg","h"))
def matrix_mul(a,b):
    return tuple(tuple(sum(a[i][k]*b[k][j] for k in range(4))
                       for j in range(4)) for i in range(4))
def columns(f):
    cols=[f(j) for j in range(4)]
    return tuple(tuple(cols[j][i] for j in range(4)) for i in range(4))
def basis(i,scale=1):
    return tuple(scale if j==i else 0 for j in range(4))
def gate_matrix(g):
    def col(j):
        c=j&1
        if g=="h":
            return tuple(((-1 if c and (i&1) else 1) if i//2==j//2 else 0)
                         for i in range(4))
        if g=="s":return basis(j,1j if c else 1)
        if g=="sdg":return basis(j,-1j if c else 1)
        if g=="x":return basis(j^1)
        if g=="z":return basis(j,-1 if c else 1)
        if g=="cx":return basis(j^2 if c else j)
        raise ValueError(g)
    return columns(col)
def pauli(mask):
    x,z,s=mask
    phase=(-1)**s * (1j)**((x&z).bit_count())
    return columns(lambda j:basis(j^x,phase*(-1)**((j&z).bit_count())))
def unitary(steps):
    u=columns(basis)
    # steps are in backward propagation order, execution reversed.
    for g in reversed(steps):u=matrix_mul(gate_matrix(g),u)
    return u
def run(log):
    seen=set(); cases=[]; controls=0; trace_rows=0
    for line in pathlib.Path(log).read_text(encoding="utf-8").splitlines():
        if not line.startswith("CERT_ROW,"):continue
        _,names,x,z,s,u,v,t,ok,trace=line.split(",",9)
        gs=tuple(names.split(":")) if names else ()
        start=tuple(map(int,(x,z,s)));goal=tuple(map(int,(u,v,t)))
        states=[tuple(map(int,row.split(","))) for row in trace.split(";") if row]
        assert ok=="true" and (gs,start) not in seen
        seen.add((gs,start))
        p=ProgramIR(2,tuple(Operation(g,(0,1) if g=="cx" else (0,)) for g in reversed(gs)))
        after=Observable(2,*start);before=Observable(2,*goal)
        r=image(p,after,certificate=True)
        assert r.status=="PASS" and r.image.mask_for(2)==goal
        assert [o.mask_for(2) for o in r.trace]==states
        assert r.work==len(gs)==len(states)
        m=unitary(gs)
        assert matrix_mul(m,pauli(goal))==matrix_mul(pauli(start),m)
        assert transition(p,before,after).status=="PASS"
        assert transition(p,Observable(2,goal[0],goal[1],goal[2]^1),after).status=="FAIL"
        if len(gs)>1:
            assert image(p,after,max_work=len(gs)-1).status=="INCONCLUSIVE"
            controls+=1
        controls+=1
        trace_rows+=len(states)
        cases.append({"steps":gs,"start":start,"goal":goal,"trace":states,"program_sha256":p.digest})
    expected=set(itertools.product(SEQUENCES,itertools.product(range(4),range(4),range(2))))
    assert seen==expected,(len(seen),len(expected))
    result={"scope":"Two wires, fixed wire orientation, six Clifford gates; finite cross-language tests, not refinement proof",
            "cases":len(cases),"trace_rows":trace_rows,"negative_controls":controls,"rows":cases}
    pathlib.Path("lean-certificate-differential.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print({k:v for k,v in result.items() if k!="rows"})
if __name__=="__main__":run(sys.argv[1])

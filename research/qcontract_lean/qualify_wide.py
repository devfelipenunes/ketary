"""Check Lean arbitrary-width local propagation against installed Python masks.

Fixtures are bounded differential evidence, not an implementation refinement theorem.
"""
import json
import pathlib
import sys
from qcontract.models import Observable, Operation, ProgramIR
from qcontract.wide_clifford import image

WIDTHS=(1,2,3,5,8)
SEEDS=(0,1,2,3,5,7,11,19)
GATES=("h","s","sdg","x","z")
def run(log):
    expected=[]
    for n in WIDTHS:
        for i in range(n):
            for seed in SEEDS:
                a=((17*seed+3)%(1<<n),(23*seed+5)%(1<<n),seed%2)
                for g in GATES:
                    expected.append((n,g,i,-1,*a))
                for j in range(n):
                    if i!=j:expected.append((n,"cx",i,j,*a))
    rows=[];keys=[]
    for line in pathlib.Path(log).read_text(encoding="utf-8").splitlines():
        if not line.startswith("WIDE_ROW,"):continue
        _,n,g,i,j,x,z,s,u,v,t=line.split(",")
        n,i,j,x,z,s,u,v,t=map(int,(n,i,j,x,z,s,u,v,t))
        keys.append((n,g,i,j,x,z,s))
        p=ProgramIR(n,(Operation(g,(i,j) if g=="cx" else (i,)),))
        a=Observable(n,x,z,s)
        r=image(p,a,certificate=True)
        assert r.status=="PASS" and r.image.mask_for(n)==(u,v,t)
        assert len(r.trace)==1 and r.trace[0]==r.image
        keep=((1<<n)-1)^((1<<i)|((1<<j) if g=="cx" else 0))
        assert (u&keep,z&keep)==(x&keep,v&keep)
        rows.append({"width":n,"gate":g,"wire":i,"target":j,"in":[x,z,s],"out":[u,v,t]})
    assert keys==expected,(len(keys),len(expected))
    out={"scope":"Finite width and position differential; no packed update refinement proof","cases":len(rows),"rows":rows}
    pathlib.Path("lean-wide-differential.json").write_text(json.dumps(out,indent=2),encoding="utf-8")
    print("Wide mask differential:",len(rows),"rows matched")
if __name__=="__main__":run(sys.argv[1])

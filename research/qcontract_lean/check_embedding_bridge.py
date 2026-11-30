"""Cross-check local H/CX embeddings in installed wide wheel, using audited Lean rows."""
import itertools,json,sys
from pathlib import Path
from qcontract_v0_preview import Circuit,Observable
from qcontract_v0_preview.wide_clifford import image
from qcontract_v0_preview.portable_clifford import independent_step
def main():
    rows={}
    for line in Path(sys.argv[1]).read_text().splitlines():
        if line.startswith("PAULI_ROW,"):
            _,g,*v=line.split(",")
            if g not in ("h","cx"):continue
            x,z,s,u,w,t=map(int,v);rows[g,x,z,s]=(u,w,t)
    assert len(rows)==64
    count=0
    for n,positions in ((2,[(0,1),(1,0)]),(8,[(0,7),(7,0),(2,5)]),(64,[(0,63),(63,0),(31,32)]),(1024,[(0,1023),(1023,0),(511,512)])):
        for c,t in positions:
            mask=(1<<c)|(1<<t);full=(1<<n)-1
            def lift(m):return ((m&1)<<c)|(((m>>1)&1)<<t)
            for (g,x,z,s),(u,v,neg) in rows.items():
                p=Circuit(n);p.append(g, *((c,t) if g=="cx" else (c,)));p=p.snapshot()
                for bx,bz in ((0,0),(full,0),(0,full),(full,full)):
                    bx&=~mask;bz&=~mask
                    a=Observable(n,bx|lift(x),bz|lift(z),s)
                    expected=Observable(n,bx|lift(u),bz|lift(v),neg)
                    assert image(p,a).image==expected
                    assert independent_step(a,p.operations[0])==expected
                    count+=1
    print(json.dumps(dict(status="passed",controls=count,scope="Finite embedding conformance using Lean local table; two engines, not general Python refinement"),indent=2))
if __name__=="__main__":main()

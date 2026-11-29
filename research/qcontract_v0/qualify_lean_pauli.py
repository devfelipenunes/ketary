"""Compare all finite Lean table rows to both Python Clifford engines."""
import pathlib
import sys
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from research.qcontract_v0.models import Observable,Operation,ProgramIR
from research.qcontract_v0.wide_clifford import image
from research.qcontract_v0.test_wide_clifford import CliffordTests

def main():
    lines=pathlib.Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()
    rows={}
    for line in lines:
        if not line.startswith("PAULI_ROW,"):continue
        _,gate,*v=line.split(",")
        x,z,s,u,w,t=map(int,v)
        key=(gate,x,z,s)
        assert key not in rows
        rows[key]=(u,w,t)
    expected={(g,x,z,s) for g in ("h","s","sdg","x","z","cx")
              for x in range(4) for z in range(4) for s in range(2)}
    assert set(rows)==expected
    fixture=CliffordTests()
    for (g,x,z,s),out in rows.items():
        p=ProgramIR(2,(Operation(g,(0,1) if g=="cx" else (0,)),))
        o=Observable(2,x,z,s)
        assert image(p,o).image.mask_for(2)==out
        fixture.assert_image(p,o)  # independent numerical matrix semantics
    audit=[line for line in lines if "local_generator_agreement" in line and "axiom" in line]
    assert len(audit)==1,audit
    assert "sorryAx" not in lines and "sorryAx" not in audit[0]
    if "depends on axioms:" in audit[0]:
        items=audit[0].split("depends on axioms:",1)[1].strip().strip("[]").split(",")
        assert all(v.strip() in {"propext","Classical.choice","Quot.sound"} for v in items),audit
    else:assert "does not depend on any axioms" in audit[0],audit
    print("192 local signed Pauli rows matched Python and dense numerical oracle",audit[0])

if __name__=="__main__":main()

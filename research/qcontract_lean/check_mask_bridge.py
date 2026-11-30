"""Compare Lean numeric mask admission with pinned wheel's typed decoder."""
import json,sys
from pathlib import Path
from qcontract_v0_preview import Observable
from qcontract_v0_preview.portable_clifford import read_o
def main():
    count=ok_count=bad_count=0
    for line in Path(sys.argv[1]).read_text().splitlines():
        if not line.startswith("MASK_ROW|"):continue
        _,w,x,z,s,ok=line.split("|")
        w,x,z,s=map(int,(w,x,z,s));assert ok in ("true","false")
        try:
            o=read_o(w,[x,z,s])
        except (TypeError,ValueError):
            assert ok=="false",(w,x,z,s);bad_count+=1
        else:
            assert ok=="true" and o.mask_for(w)==(x,z,s)
            ok_count+=1
        count+=1
    assert count==384
    malformed=0
    for w in (1,2,64,1024):
        for row in ([],[0,0],[0,0,0,0],(0,0,0),[True,0,0],[0,False,0],[0,0,True],[-1,0,0],[0,-1,0],[0,0,-1],[0.0,0,0],[0,0.0,0],[0,0,0.0],["0",0,0]):
            try:read_o(w,row)
            except (ValueError,TypeError):malformed+=1
            else:raise AssertionError((w,row))
    print(json.dumps(dict(status="passed",numeric_rows=count,accepted=ok_count,rejected=bad_count,syntactic_negative_controls=malformed,
        scope="Lean natural-number mask model; Python shape/type negatives separate; not verified JSON parser"),indent=2))
if __name__=="__main__":main()

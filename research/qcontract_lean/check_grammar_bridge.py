"""Restricted token renderer: finite bytes comparison to frozen SDK."""
import json,sys
from pathlib import Path
from qcontract_v0_preview.models import canonical
from qcontract_v0_preview.portable_clifford import read_o
def main():
    rows={}
    for line in Path(sys.argv[1]).read_text().splitlines():
        if line.startswith("GRAMMAR|"):
            _,w,raw=line.split("|");assert int(w) not in rows;rows[int(w)]=raw.encode("ascii")
    assert set(rows)=={0,1,2,64,1024}
    assert rows[0]==b"[]"
    count=0
    for w,raw in rows.items():
        data=json.loads(raw);assert canonical(data)==raw
        if w:
            m=(1<<w)-1
            assert data==[[0,m,0],[m,0,1],[m,m,0]]
            for row in data:assert read_o(w,row).mask_for(w)==tuple(row);count+=1
        for mutated in (b" "+raw,raw+b"\n"):
            assert json.loads(mutated)==data and canonical(json.loads(mutated))!=mutated
    print(json.dumps(dict(status="passed",fragments=len(rows),rows=count,noncanonical_fragments=2*len(rows),
        scope="Finite ASCII bytes comparison; no lexical parser or full certificate proof"),indent=2))
if __name__=="__main__":main()

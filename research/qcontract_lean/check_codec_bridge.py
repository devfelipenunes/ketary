"""Trace fragment byte conformance; not a proof of the JSON grammar."""
import json,sys,itertools
from pathlib import Path
from qcontract_v0_preview import Circuit,Observable,transition
from qcontract_v0_preview.models import canonical
from qcontract_v0_preview.portable_clifford import produce,replay,read_o
from qcontract_v0_preview.wide_clifford import image
def main():
    rows={};wide={}
    for l in Path(sys.argv[1]).read_text().splitlines():
        if l.startswith("JSON_ROW|"):
            _,g,obs,raw=l.split("|");key=(g,*map(int,obs.split(",")));assert key not in rows;rows[key]=raw.encode("ascii")
        elif l.startswith("JSON_WIDE|"):
            _,w,raw=l.split("|");assert int(w) not in wide;wide[int(w)]=raw.encode("ascii")
    assert set(rows)==set(itertools.product(("h","s","sdg","x","z","cx"),range(4),range(4),range(2)))
    assert set(wide)=={1,2,64,1024}
    for (g,x,z,s),raw in rows.items():
        c=Circuit(2);c.append(g,*((0,1) if g=="cx" else (0,)));p=c.snapshot()
        a=Observable(2,x,z,s);b=image(p,a).image
        claim=transition("codec",before=b,after=a);cert=produce(p,claim)
        assert cert is not None and canonical(json.loads(cert)["trace"])==raw
        assert canonical(json.loads(raw))==raw
        assert replay(p,claim,cert).status=="valid"
        assert replay(p,claim,cert+b"\n").status=="invalid"
    for w,raw in wide.items():
        parsed=json.loads(raw);m=(1<<w)-1
        assert parsed==[[0,0,0],[m,0,1],[0,m,0],[m,m,1]]
        assert canonical(parsed)==raw
        for row in parsed:assert read_o(w,row).mask_for(w)==tuple(row)
    print(json.dumps(dict(status="passed",single_gate_trace_fragments=len(rows),wide_fragments=len(wide),wide_rows=4*len(wide),noncanonical_certificate_controls=len(rows),scope="Finite canonical trace array conformance; no JSON grammar or SHA proof"),indent=2))
if __name__=="__main__":main()

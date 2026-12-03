"""E02: compare JSONL envelope vs raw LF frame, same native binary and verifier."""
import json,pathlib,random,statistics,time
from verify import Session,request
from qcontract.models import Observable,Operation,ProgramIR,canonical
from qcontract.contracts import Claim
from qcontract.wide_clifford import image
from qcontract.portable_clifford import produce,replay

def main():
    cells=[]
    for n in (8,64,1024):
        ops=tuple(Operation("h",(i%n,)) for i in range(224))
        p=ProgramIR(n,ops)
        for kind,x,z in (("small",0,0),("wide",2**n-1,2**n-1)):
            a=Observable(n,x,z,0);b=image(p,a).image
            c=Claim("transport","transition",a,b)
            raw=produce(p,c);assert replay(p,c,raw).status=="valid"
            args=(p.to_json(),canonical(c.to_data()),raw)
            cells.append(({"width":n,"gates":len(ops),"mask":kind,"certificate_bytes":len(raw),
                         "jsonl_ns":[],"framed_ns":[]},args))
    rng=random.Random(807)
    with Session(framed=False) as base,Session(framed=True) as opt:
        for cell,args in cells:
            assert base.query(request(*args,framed=False))==opt.query(request(*args,framed=True))=="valid:PASS"
        for repeat in range(9):
            order=list(range(len(cells)));rng.shuffle(order)
            for i in order:
                cell,args=cells[i]
                for key,session,framed in ([("jsonl_ns",base,False),("framed_ns",opt,True)] if repeat%2 else [("framed_ns",opt,True),("jsonl_ns",base,False)]):
                    row=request(*args,framed=framed);t=time.perf_counter_ns()
                    assert session.query(row)=="valid:PASS"
                    cell[key].append(time.perf_counter_ns()-t)
        for cell,args in cells:
            bad=(*args[:2],args[2]+b" ")
            assert base.query(request(*bad,framed=False))==opt.query(request(*bad,framed=True))=="invalid"
            assert base.query(request(*args,budget=223,framed=False))==opt.query(request(*args,budget=223,framed=True))=="exhausted"
    for cell,args in cells:
        for k in ("jsonl_ns","framed_ns"):cell[k.replace("_ns","_median_ns")]=statistics.median(cell[k])
    report={"scope":"Same compiled executable and verifyBytes; transport only. Matched 224 gates, varying mask size. Shared CI, not dedicated host.","pairs":54,"negative_pairs":12,"cells":[c for c,a in cells]}
    pathlib.Path("transport-results.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report)
if __name__=="__main__":main()

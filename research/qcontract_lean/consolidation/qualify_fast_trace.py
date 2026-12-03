"""E02 strict trace scanner differential and warm same-binary timing."""
import copy,json,pathlib,random,statistics,time
from verify import request,Session
from qcontract.models import Observable,Operation,ProgramIR,canonical
from qcontract.contracts import Claim
from qcontract.portable_clifford import produce,replay
from qcontract.wide_clifford import image

def main():
    cells=[];controls=[]
    for n in (8,64,1024):
        for depth in (28,224):
            p=ProgramIR(n,tuple(Operation("h",(i%n,)) for i in range(depth)))
            for kind in ("small","wide"):
                x=z=0 if kind=="small" else 2**n-1
                a=Observable(n,x,z,0);b=image(p,a).image
                c=Claim("fast_trace","transition",a,b);raw=produce(p,c)
                assert replay(p,c,raw).status=="valid"
                args=(p.to_json(),canonical(c.to_data()),raw)
                row=request(*args,framed=True)
                cells.append(({"width":n,"gates":depth,"mask":kind,"bytes":len(raw),
                    "reference_ns":[],"fast_ns":[]},row))
                obj=json.loads(raw)
                token=b'"trace":[['
                xval=str(obj["trace"][0][0]).encode("ascii")
                assert token+xval+b"," in raw
                variants=[raw.replace(token+xval+b",",token+b"0"+xval+b",",1),
                    raw.replace(token+xval+b",",token+xval+b".0,",1),
                    raw.replace(token+xval+b",",token+xval+b"e0,",1),
                    raw.replace(token+xval+b",",token+b"-0,",1),
                    raw.replace(token+xval+b",",token+b"true,",1),
                    raw.replace(token+xval+b",",token+b"9"*310+b",",1),
                    raw.replace(token,token+b" ",1),
                    raw.replace(b'],"verdict"',b',],"verdict"',1),
                    raw.replace(b'"trace":',b'"trace":[],"trace":',1),
                    raw+b" ",raw.replace(b'"schema":',b'"extra":0,"schema":',1)]
                for value in (2**n,-1):
                    q=copy.deepcopy(obj);q["trace"][0][0]=value;variants.append(canonical(q))
                for value in (2,True):
                    q=copy.deepcopy(obj);q["trace"][0][2]=value;variants.append(canonical(q))
                q=copy.deepcopy(obj);q["trace"][0][2]^=1;variants.append(canonical(q))
                q=copy.deepcopy(obj);q["trace"].pop();variants.append(canonical(q))
                q=copy.deepcopy(obj);q["trace"].append(q["trace"][-1]);variants.append(canonical(q))
                for v in variants:
                    assert v!=raw
                    controls.append((request(*args[:2],v,framed=True),"invalid"))
                controls.append((request(*args,budget=depth-1,framed=True),"exhausted"))
    rng=random.Random(807)
    with Session(framed=True,fast=False) as base,Session(framed=True,fast=True) as fast:
        for cell,row in cells:
            assert base.query(row)==fast.query(row)=="valid:PASS"
        for rep in range(9):
            order=list(range(len(cells)));rng.shuffle(order)
            for i in order:
                cell,row=cells[i]
                for key,session in ([("reference_ns",base),("fast_ns",fast)] if rep%2 else [("fast_ns",fast),("reference_ns",base)]):
                    t=time.perf_counter_ns();answer=session.query(row);dt=time.perf_counter_ns()-t
                    assert answer=="valid:PASS";cell[key].append(dt)
        for row,want in controls:
            assert base.query(row)==fast.query(row)==want
    for cell,row in cells:
        for k in ("reference_ns","fast_ns"):cell[k.replace("_ns","_median_ns")]=statistics.median(cell[k])
    report={"scope":"Optional strict canonical ASCII trace scanner, same native binary and typed replay; differential evidence only, shared CI.",
        "pairs":9*len(cells),"controls":len(controls),"cells":[c for c,r in cells]}
    pathlib.Path("fast-trace-results.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report)
if __name__=="__main__":main()

"""Compare mixed-wire Lean trace certificates with frozen installed core."""
import json
import pathlib
import sys
from qcontract.models import Observable, Operation, ProgramIR
from qcontract.wide_clifford import image, transition

WIDTHS=(1,3,8,64,128,1024)
SEEDS=(0,1,2,3,5,7,11,19)
def expected_ops(n):
    last=n-1;mid=n//2
    return ([("h",(0,)),("s",(last,))]+
            ([("cx",(0,last))] if last!=0 else [])+
            [("x",(mid,)),("sdg",(0,))]+
            ([("cx",(last,mid))] if last!=mid else [])+[("z",(last,))])
def run(log):
    rows=[];seen=[];trace_count=0;negative_controls=0
    for line in pathlib.Path(log).read_text(encoding="utf-8").splitlines():
        if not line.startswith("WIDE_CERT,"):continue
        _,n,ops,x,z,s,u,v,t,ok,bad,budget,short,trace=line.split(",",13)
        n=int(n);a=tuple(map(int,(x,z,s)));goal=tuple(map(int,(u,v,t)))
        gs=[(parts[0],tuple(map(int,parts[1:]))) for parts in (g.split(":") for g in ops.split(";"))]
        assert gs==expected_ops(n)
        assert (ok,bad,budget,short)==("true","false","false","false")
        states=[tuple(map(int,row.split(","))) for row in trace.split(";")]
        p=ProgramIR(n,tuple(Operation(g,w) for g,w in reversed(gs)))
        start=Observable(n,*a);end=Observable(n,*goal)
        r=image(p,start,certificate=True)
        assert r.status=="PASS" and r.image==end and len(states)==r.work==len(gs)
        assert [x.mask_for(n) for x in r.trace]==states
        assert transition(p,end,start).status=="PASS"
        wrong=Observable(n,goal[0],goal[1],goal[2]^1)
        assert transition(p,wrong,start).status=="FAIL"
        assert image(p,start,max_work=len(gs)-1).status=="INCONCLUSIVE"
        seen.append((n,a));trace_count+=len(states);negative_controls+=3
        rows.append({"width":n,"steps":gs,"start":a,"goal":goal,"trace":states,"program_sha256":p.digest})
    expected=[(n,((seed*17+2**(n-1))%(2**n),(seed*23+2**(n-1))%(2**n),seed%2))
              for n in WIDTHS for seed in SEEDS]
    assert seen==expected,(len(seen),len(expected))
    out={"scope":"Typed wide bit-level certificates; finite installed Python differential, not global matrix or serialization proof",
         "cases":len(rows),"trace_rows":trace_count,"lean_negative_controls":negative_controls,"rows":rows}
    pathlib.Path("lean-wide-certificate-differential.json").write_text(json.dumps(out,indent=2),encoding="utf-8")
    print({k:v for k,v in out.items() if k!="rows"})
if __name__=="__main__":run(sys.argv[1])

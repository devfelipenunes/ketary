"""C04/C05: analytic GHZ repetition-code transitions and matched byte replay."""
import copy
import json
import pathlib
import statistics
import time
from verify import request,run_requests
from qcontract.models import Observable,Operation,ProgramIR,canonical
from qcontract.contracts import Claim
from qcontract.portable_clifford import produce,replay

def cases():
    for n in (3,5,9,64,1024):
        enc=(Operation("h",(0,)),)+tuple(Operation("cx",(0,j)) for j in range(1,n))
        invariants=[("logical_x",Observable(n,2**n-1,0),Observable(n,0,1))]
        # U† Z0 Zj U = Zj, including the final edge on large widths.
        for j in sorted({1,n-1}):
            invariants.append((f"check_{j}",Observable(n,0,1|(1<<j)),Observable(n,0,1<<j)))
        for fault in (False,True):
            ops=enc+((Operation("x",(1,)),) if fault else ())
            p=ProgramIR(n,ops)
            for name,after,before in invariants:
                claim=Claim(name,"transition",after,before)
                want="FAIL" if fault and name=="check_1" else "PASS"
                raw=produce(p,claim);assert raw is not None
                r=replay(p,claim,raw);assert r.status=="valid" and r.verdict==want
                yield p,claim,raw,want

def main():
    rows=[];expected=[];labels=[];valid=[];mutants=0
    def add(p,c,raw,want,budget=2_000_000,program=None,claim=None):
        rows.append(request(p.to_json() if program is None else program,
            canonical(c.to_data()) if claim is None else claim,raw,budget))
        expected.append(want);labels.append((p.width,c.name))
    for p,c,raw,want in cases():
        valid.append((p,c,raw,want))
        add(p,c,raw,"valid:"+want)
        obj=json.loads(raw)
        variants=[]
        for field,value in (("verdict","FAIL" if want=="PASS" else "PASS"),
                            ("program_digest","0"*64),("schema","bad"),("extra",0)):
            o=copy.deepcopy(obj);o[field]=value;variants.append(canonical(o))
        o=copy.deepcopy(obj);o["trace"][0][2]^=1;variants.append(canonical(o))
        o=copy.deepcopy(obj);o["trace"]=o["trace"][:-1];variants.append(canonical(o))
        o=copy.deepcopy(obj);o["trace"][0][2]=True;variants.append(canonical(o))
        variants += [raw+b" ",raw.replace(b'"width":'+str(p.width).encode()+b'}',
            b'"width":'+str(p.width).encode()+b',"width":'+str(p.width).encode()+b'}')]
        for bad in variants:
            assert replay(p,c,bad).status=="invalid"
            add(p,c,bad,"invalid");mutants+=1
        changed=p.then(ProgramIR(p.width,(Operation("z",(0,)),)))
        add(p,c,raw,"invalid",program=changed.to_json());mutants+=1
        other=Claim(c.name+"_other","transition",c.after,c.before)
        add(p,c,raw,"invalid",claim=canonical(other.to_data()));mutants+=1
        add(p,c,raw,"exhausted",budget=len(p.operations)-1)
    start=time.perf_counter_ns();got=run_requests(rows);batch_ns=time.perf_counter_ns()-start
    assert got==expected,[(i,labels[i],x,y) for i,(x,y) in enumerate(zip(got,expected)) if x!=y][:20]
    # Same accepted certificate bytes; compare process-inclusive Lean
    # against in-process SDK replay. Different boundaries, no speedup claim.
    timings=[]
    for p,c,raw,want in [v for v in valid if v[1].name=="logical_x" and v[0].width in (3,64,1024)][:6]:
        row=request(p.to_json(),canonical(c.to_data()),raw)
        py=[];lean=[]
        for _ in range(3):
            t=time.perf_counter_ns();r=replay(p,c,raw);py.append(time.perf_counter_ns()-t)
            assert r.status=="valid" and r.verdict==want
            t=time.perf_counter_ns();assert run_requests([row])==["valid:"+want];lean.append(time.perf_counter_ns()-t)
        timings.append({"width":p.width,"gates":len(p.operations),"bytes":len(raw),"python_ns":py,
                        "lean_process_ns":lean,"python_median_ns":statistics.median(py),
                        "lean_process_median_ns":statistics.median(lean)})
    result={"scope":"GHZ encoder Pauli transition invariants; not correction threshold or hardware evidence",
        "valid":len(valid),"pass":sum(v[3]=="PASS" for v in valid),"fail":sum(v[3]=="FAIL" for v in valid),
        "mutants":mutants,"exhausted":len(valid),"requests":len(rows),"batch_ns":batch_ns,
        "timings":timings}
    pathlib.Path("consolidation-results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result)
if __name__=="__main__":main()

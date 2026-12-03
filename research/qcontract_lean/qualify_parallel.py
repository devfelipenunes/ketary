"""F10/F11/F13 research diagnostics against installed frozen core.

Residue oracle uses exact phase exponents mod 8, not floating point.
JSON replay is empirical boundary evidence; not a parser theorem.
Timing protocols are explicitly different, not a speedup comparison.
"""
import copy
import hashlib
import json
import pathlib
import statistics
import sys
import time
from qcontract.models import Observable, Operation, ProgramIR, canonical
from qcontract.contracts import Claim
from qcontract.portable_clifford import produce, replay
from qcontract.structured_t import structured_transition, replay_structured

def parse_mask(s):
    return tuple(map(int,s))

def check_t(log):
    rows=[]
    for line in pathlib.Path(log).read_text().splitlines():
        if not line.startswith("T_PHASE,"):continue
        _,k,x,b,d=line.split(",")
        k=int(k); x=int(x=="true"); b=int(b=="true"); d=int(d)
        assert d==(k*(b^x)-k*b)%8
        rows.append((k,x,b,d))
    assert len(rows)==32 and len({r[:3] for r in rows})==32
    masks=[(x,z,s) for x in range(2) for z in range(2) for s in range(2)]
    def phases(m):
        x,z,s=m
        return tuple((2*x*z+4*s+4*z*(b^x))%8 for b in range(2))
    cases=0;passes=0
    for k in range(8):
        ops=tuple(Operation("t",(0,)) for _ in range(k)) if k else (Operation("t",(0,)),Operation("tdg",(0,)))
        p=ProgramIR(1,ops)
        for after in masks:
            actual=tuple((phases(after)[b]+k*((b^after[0])-b))%8 for b in range(2))
            for before in masks:
                expected="PASS" if before[0]==after[0] and phases(before)==actual else "FAIL"
                claim=Claim("phase","transition",Observable(1,*after),Observable(1,*before))
                r=structured_transition(p,claim)
                rr=replay_structured(p,claim)
                assert r.status==rr.status==expected,(k,after,before,r,rr)
                passes+=expected=="PASS";cases+=1
    return {"phase_rows":len(rows),"sdk_cases":cases,"pass_cases":passes}

def check_json(log):
    cases=[];timings=[];mutants=0
    for line in pathlib.Path(log).read_text().splitlines():
        if not line.startswith("WIDE_CERT,"):continue
        _,n,ops,x,z,s,u,v,t,ok,bad,budget,short,trace=line.split(",",13)
        n=int(n);a=parse_mask((x,z,s));goal=parse_mask((u,v,t))
        gs=[(parts[0],tuple(map(int,parts[1:]))) for parts in (g.split(":") for g in ops.split(";"))]
        p=ProgramIR(n,tuple(Operation(g,w) for g,w in reversed(gs)))
        claim=Claim("matrix","transition",Observable(n,*a),Observable(n,*goal))
        raw=produce(p,claim); assert raw is not None
        obj=json.loads(raw)
        assert obj["trace"]==[list(parse_mask(row.split(","))) for row in trace.split(";")]
        assert obj["program_digest"]==p.digest and obj["claim"]==claim.to_data() and obj["width"]==n
        assert obj["verdict"]=="PASS"
        r=replay(p,claim,raw);assert r.status=="valid" and r.verdict=="PASS" and r.checked_steps==len(gs)
        controls=[]
        for field,value in (("width",n+1),("program_digest","0"*64),("verdict","FAIL"),("schema","bad"),("extra",0)):
            b=copy.deepcopy(obj);b[field]=value;controls.append(canonical(b))
        b=copy.deepcopy(obj);b["claim"]["name"]="other";controls.append(canonical(b))
        b=copy.deepcopy(obj);b["trace"][0][2]^=1;controls.append(canonical(b))
        b=copy.deepcopy(obj);b["trace"]=b["trace"][:-1];controls.append(canonical(b))
        b=copy.deepcopy(obj);b["trace"][0][2]=bool(b["trace"][0][2]);controls.append(canonical(b))
        controls.append(raw+b" ")
        for control in controls:assert replay(p,claim,control).status=="invalid"
        mutants+=len(controls)
        assert replay(p,claim,raw,max_work=len(gs)-1).status=="exhausted"
        cases.append({"width":n,"steps":len(gs),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()})
        # Same one fixture as Lean benchmark (top-bit masks, negative sign).
        if a==(2**(n-1),2**(n-1),1): # included only if present
            samples=[]
            for _ in range(3):
                begin=time.perf_counter_ns();r=replay(p,claim,raw);samples.append(time.perf_counter_ns()-begin)
                assert r.status=="valid"
            timings.append({"width":n,"steps":len(gs),"ns":samples})
    assert len(cases)==48
    return {"cases":len(cases),"malformed_controls":mutants,"budget_controls":len(cases),"rows":cases}

def bench(log):
    lean=[]
    for line in pathlib.Path(log).read_text().splitlines():
        if line.startswith("LEAN_CHECK_NS,"):
            _,n,g,r,ns=line.split(",")
            lean.append(dict(width=int(n),steps=int(g),repeat=int(r),ns=int(ns)))
    assert len(lean)==12 and {(r["width"],r["repeat"]) for r in lean}=={(n,k) for n in (8,64,128,1024) for k in range(3)}
    py=[]
    for n in (8,64,128,1024):
        last=n-1;mid=n//2
        gs=[("h",(0,)),("s",(last,)),("cx",(0,last)),("x",(mid,)),("sdg",(0,)),("cx",(last,mid)),("z",(last,))]
        p=ProgramIR(n,tuple(Operation(g,w) for g,w in reversed(gs)))
        from qcontract.wide_clifford import image
        a=Observable(n,2**(n-1),2**(n-1),1);goal=image(p,a).image
        claim=Claim("bench","transition",a,goal);raw=produce(p,claim)
        for repeat in range(3):
            start=time.perf_counter_ns();r=replay(p,claim,raw);elapsed=time.perf_counter_ns()-start
            assert r.status=="valid"
            py.append(dict(width=n,steps=len(gs),repeat=repeat,ns=elapsed,bytes=len(raw)))
    return {"scope":"Shared runner diagnostic, Lean typed checker vs Python canonical byte replay, no speedup claim","lean_typed_check":lean,"python_json_replay":py}

if __name__=="__main__":
    task=sys.argv[1]
    checks={"phase":check_t,"json":check_json,"benchmark":bench}
    out={task:checks[task](sys.argv[2])}
    pathlib.Path(f"lean-{task}-diagnostic.json").write_text(json.dumps(out,indent=2))
    print({k:{kk:vv for kk,vv in v.items() if kk not in ("rows","lean_typed_check","python_json_replay")} for k,v in out.items()})

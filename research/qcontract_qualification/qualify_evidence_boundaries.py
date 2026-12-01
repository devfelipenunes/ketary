"""Research-only differential boundary qualification on frozen wheel."""
import argparse,hashlib,json,os,random,statistics,sys,time
from pathlib import Path
from qcontract_v0_preview import Circuit,Observable,transition,state_eigen,verify
from qcontract_v0_preview.contracts import ContractIR
from qcontract_v0_preview.models import canonical
from qcontract_v0_preview.wide_clifford import image
from qcontract_v0_preview import portable_report as pr,portable_clifford as pc
from evidence_prototype import incremental_report,structured_check
SHA="fa61c323c3edf76599324abb2fb8226c601ac120d10c3145492f8c53ddf30dbe"
def make(n,g,k):
    rng=random.Random(81329+n+g);c=Circuit(n)
    for i in range(g):
        gate=rng.choice(("h","s","sdg","x","z","cx"));w=rng.randrange(n)
        wires=(w,(w+1+rng.randrange(n-1))%n) if gate=="cx" else (w,)
        c.append(gate,*wires)
    p=c.snapshot();claims=[]
    for i in range(k):
        o=Observable(n,rng.getrandbits(n),rng.getrandbits(n),i%2)
        b=image(p,o).image
        if i%4==0:claims.append(state_eigen(f"row-{i}-é",observable=o))
        elif i%4==1:claims.append(transition(f"row-{i}-é",before=Observable(n,b.x,b.z,b.sign^1),after=o))
        else:claims.append(transition(f"row-{i}-é",before=b,after=o))
    return p,ContractIR(n,tuple(claims))
def pair(p,plan,work=2_000_000,ew=2_000_000):
    vs=verify(p,plan,max_work=work)
    t=time.perf_counter_ns();raw=pr._report_from_verdicts(p,plan,vs,max_work=work,evidence_work=ew);bt=time.perf_counter_ns()-t
    t=time.perf_counter_ns();opt=incremental_report(p,plan,vs,max_work=work,evidence_work=ew,reuse_identity=True);ot=time.perf_counter_ns()-t
    assert opt==raw and len(raw)<=pr.MAX_BYTES
    t=time.perf_counter_ns();b=pr.check_report(p,plan,raw,max_work=work);br=time.perf_counter_ns()-t
    t=time.perf_counter_ns();o=structured_check(p,plan,raw,max_work=work);orr=time.perf_counter_ns()-t
    assert b==o
    obj=json.loads(raw)
    return raw,dict(bytes=len(raw),status=b.status,valid_rows=sum(x.status=="valid" for x in b.rows),unavailable_rows=sum(x.status=="unavailable" for x in b.rows),
        certificates=sum(x["evidence"] is not None for x in obj["rows"]),baseline_produce_ns=bt,prototype_produce_ns=ot,baseline_replay_ns=br,prototype_replay_ns=orr)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("wheel");ap.add_argument("--width",type=int,required=True);ap.add_argument("--gates",type=int,required=True);ap.add_argument("--claims",type=int,required=True);a=ap.parse_args()
    assert hashlib.sha256(Path(a.wheel).read_bytes()).hexdigest()==SHA and sys.version_info[:2]==(3,12)
    p,plan=make(a.width,a.gates,a.claims);raw,first=pair(p,plan)
    assert first["status"] in ("valid","partial")
    if a.gates>pc.MAX_TRACE:assert first["certificates"]==0
    if a.gates<=pc.MAX_TRACE and a.width>=512 and a.claims>=32:assert first["status"]=="partial" and first["certificates"]<a.claims
    obj=json.loads(raw);mutations=[]
    def change(fn):
        x=json.loads(raw);fn(x);mutations.append(canonical(x))
    for field,value in (("width",True),("width",1.0),("max_work",True),("evidence_work",0),("program","x"),("contract","x"),("schema","x"),("profile","x"),("engine","x")):
        change(lambda x,f=field,v=value:x.__setitem__(f,v))
    for field,value in (("quota",True),("logical_work",-1),("name","other"),("route","native"),("status",[])):
        change(lambda x,f=field,v=value:x["rows"][0].__setitem__(f,v))
    mutations += [raw+b" ",raw[:-1],b'{"width":1,'+raw[1:],b'null',b'[]',b'{"x":NaN}',b'\xff',b' '* (pr.MAX_BYTES+1)]
    idx=next((i for i,x in enumerate(obj["rows"]) if x["evidence"] is not None),None)
    if idx is not None:
        for field,value in (("width",True),("width",float(a.width)),("claim",None),("trace",[]),("program_digest","x"),("verdict","FAIL"),("schema","x"),("extra",0)):
            change(lambda x,f=field,v=value:x["rows"][idx]["evidence"].__setitem__(f,v))
        for pos,val in ((0,True),(0,-1),(1,1<<a.width),(2,2),(2,0.0)):
            change(lambda x,j=pos,v=val:x["rows"][idx]["evidence"]["trace"][0].__setitem__(j,v))
        change(lambda x:x["rows"][idx]["evidence"]["trace"][0].__setitem__(2,x["rows"][idx]["evidence"]["trace"][0][2]^1))
        change(lambda x:x["rows"][idx].__setitem__("image",None))
        # Nested duplicate must be rejected at outer parsing.
        mutations.append(raw.replace(b'"trace":[',b'"trace":[],"trace":[',1))
    invalid=0
    for bad in mutations:
        base=pr.check_report(p,plan,bad);opt=structured_check(p,plan,bad)
        assert opt==base and base.status=="invalid",(base,opt)
        invalid+=1
    # Test actual work limits without patching runtime constants.
    controls=[]
    for work,ew in ((1,2_000_000),(a.gates*a.claims,1),(a.gates*a.claims,max(1,a.gates)),(max(1,a.gates*a.claims-1),2_000_000)):
        _,result=pair(p,plan,work,ew);controls.append(dict(work=work,evidence_work=ew,**result))
    # Exercise actual cap at outer boundary, without changing installed constants.
    assert structured_check(p,plan,b" "*(pr.MAX_BYTES+1)).status=="invalid"
    print(json.dumps(dict(status="passed",width=a.width,gates=a.gates,claims=a.claims,first=first,budget_controls=controls,mutations=invalid,cap=pr.MAX_BYTES,trace_cap=pc.MAX_TRACE,
        scope="Actual caps, finite differential tests. Single timing observation per workload; not a benchmark claim. No runtime changes."),indent=2))
if __name__=="__main__":main()

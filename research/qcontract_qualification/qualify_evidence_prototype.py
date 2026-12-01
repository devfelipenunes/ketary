"""Differential byte, verdict, resource and performance qualification (author-run)."""
import argparse,gc,hashlib,json,math,os,platform,random,resource,statistics,sys,time,tracemalloc
from pathlib import Path
from qcontract_v0_preview import Circuit,Observable,transition,state_eigen,verify
from qcontract_v0_preview.contracts import ContractIR
from qcontract_v0_preview.models import canonical
from qcontract_v0_preview import portable_report as pr
from qcontract_v0_preview.wide_clifford import image
from evidence_prototype import incremental_report,structured_check
SHA="fa61c323c3edf76599324abb2fb8226c601ac120d10c3145492f8c53ddf30dbe"
def stat(xs):
    s=sorted(xs);return dict(p50_ns=statistics.median(s),p95_ns=s[math.ceil(.95*len(s))-1],raw_ns=xs)
def outcome(fn):
    try:return ("ok",fn())
    except (TypeError,ValueError) as e:return (type(e).__name__,str(e))
def timed(fn):
    t=time.perf_counter_ns();v=fn();return v,time.perf_counter_ns()-t
def main():
    ap=argparse.ArgumentParser();ap.add_argument("wheel");ap.add_argument("--width",type=int,required=True)
    ap.add_argument("--gates",type=int,required=True);ap.add_argument("--samples",type=int,default=5);a=ap.parse_args()
    assert hashlib.sha256(Path(a.wheel).read_bytes()).hexdigest()==SHA and sys.version_info[:2]==(3,12)
    assert 2<=a.width<=1024 and 1<=a.gates<=1024 and a.samples>=5
    n=a.width;rng=random.Random(61827);c=Circuit(n)
    for _ in range(a.gates):
        g=rng.choice(("h","s","sdg","x","z","cx"));i=rng.randrange(n)
        wires=(i,(i+1+rng.randrange(n-1))%n) if g=="cx" else (i,)
        c.append(g,*wires)
    p=c.snapshot();claims=[]
    for i in range(8):
        after=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2))
        before=image(p,after).image
        if i%4==0:claims.append(transition(f"c{i}",before=before,after=after))
        elif i%4==1:claims.append(transition(f"c{i}",before=Observable(n,before.x,before.z,before.sign^1),after=after))
        elif i%4==2:claims.append(state_eigen(f"c{i}",observable=after))
        else:claims.append(state_eigen(f"c{i}",observable=Observable(n,0,0,0)))
    rows=[]
    for k in (1,8):
        plan=ContractIR(n,tuple(claims[:k]));vs=verify(p,plan)
        raw=pr._report_from_verdicts(p,plan,vs);checked=pr.check_report(p,plan,raw)
        assert checked.status=="valid"
        base=lambda:pr._report_from_verdicts(p,plan,vs)
        inc=lambda:incremental_report(p,plan,vs)
        opt=lambda:incremental_report(p,plan,vs,reuse_identity=True)
        old=lambda:pr.check_report(p,plan,raw)
        new=lambda:structured_check(p,plan,raw)
        routes={"base_produce":base,"incremental_produce":inc,"identity_produce":opt,"base_replay":old,"structured_replay":new,
                "base_pipeline":lambda:pr.check_report(p,plan,base()),"prototype_pipeline":lambda:structured_check(p,plan,opt())}
        for route,fn in routes.items():assert fn()==(raw if route.endswith("produce") else checked)
        rec=[]
        for _ in range(a.samples):
            order=list(routes);rng.shuffle(order);row={"order":order}
            for route in order:
                v,dt=timed(routes[route]);assert v==(raw if route.endswith("produce") else checked);row[route]=dt
            rec.append(row)
        differential=0
        # Actual budget boundaries, including partial evidence and exhausted replay.
        for work in (1,max(1,a.gates-1),a.gates,a.gates*k,2_000_000):
            for ew in (1,a.gates,2_000_000):
                vv=verify(p,plan,max_work=work)
                baseline=outcome(lambda:pr._report_from_verdicts(p,plan,vv,max_work=work,evidence_work=ew))
                for reuse in (False,True):
                    assert outcome(lambda:incremental_report(p,plan,vv,max_work=work,evidence_work=ew,reuse_identity=reuse))==baseline
                    differential+=1
                if baseline[0]=="ok":
                    assert structured_check(p,plan,baseline[1],max_work=work)==pr.check_report(p,plan,baseline[1],max_work=work);differential+=1
        # Reduced cap stress is an author-run diagnostic, not a modification of the installed wheel source.
        orig=pr.MAX_BYTES
        try:
            for cap in (1,len(raw)//2,len(raw)-1,len(raw),len(raw)+1,orig):
                pr.MAX_BYTES=cap
                expected=outcome(base)
                assert outcome(inc)==expected and outcome(opt)==expected;differential+=2
                if expected[0]=="ok":
                    assert structured_check(p,plan,expected[1])==pr.check_report(p,plan,expected[1]);differential+=1
        finally:pr.MAX_BYTES=orig
        # Corrupt outer and inner fields, trace, types, identity, duplicate keys, noncanonical bytes.
        mutations=[raw+b"\n",b'{"width":1,'+raw[1:],raw[:-1],b"null",b"[]",b'{"x":NaN}']
        for field,value in (("width",True),("program","0"*64),("max_work",True),("contract","x")):
            x=json.loads(raw);x[field]=value;mutations.append(canonical(x))
        for field,value in (("width",True),("program_digest","0"*64),("verdict","FAIL"),("claim",{}),("trace",[]),("schema","wrong")):
            x=json.loads(raw);x["rows"][0]["evidence"][field]=value;mutations.append(canonical(x))
        for index,value in ((0,True),(1,1<<n),(2,2)):
            x=json.loads(raw);x["rows"][0]["evidence"]["trace"][0][index]=value;mutations.append(canonical(x))
        x=json.loads(raw);x["rows"][0]["evidence"]["trace"][0][2]^=1;mutations.append(canonical(x))
        x=json.loads(raw);x["rows"][0]["status"]="FAIL";mutations.append(canonical(x))
        x=json.loads(raw);x["rows"][0]["quota"]=True;mutations.append(canonical(x))
        x=json.loads(raw);x["rows"][0]["evidence"]["extra"]=1;mutations.append(canonical(x))
        for bad in mutations:
            assert pr.check_report(p,plan,bad).status=="invalid"
            assert structured_check(p,plan,bad)==pr.check_report(p,plan,bad)
        mem={}
        for route in ("base_pipeline","prototype_pipeline"):
            gc.collect();tracemalloc.start()
            v=routes[route]();current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
            assert v==checked;mem[route]=dict(current_python_bytes=current,peak_python_bytes=peak)
        rows.append(dict(claims=k,bytes=len(raw),differential=differential,mutations=len(mutations),
            timing={route:stat([r[route] for r in rec]) for route in routes},records=rec,memory=mem))
    # Repeat on one-obligation workload. Bounded diagnostic, not multi-hour leak proof.
    plan=ContractIR(n,(claims[0],));vs=verify(p,plan);want=pr.check_report(p,plan,pr._report_from_verdicts(p,plan,vs))
    gc.collect();tracemalloc.start();points=[]
    for i in range(64):
        assert structured_check(p,plan,incremental_report(p,plan,vs,reuse_identity=True))==want
        if i%16==15:gc.collect();points.append(tracemalloc.get_traced_memory()[0])
    current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    print(json.dumps(dict(status="passed",width=n,gates=a.gates,python=sys.version,platform=platform.platform(),
        rows=rows,soak=dict(iterations=64,points=points,current=current,peak=peak),rss_highwater_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        scope="Research only; exact byte and verdict equivalence over finite controls. Outer canonical/identity/size and independent generator checks unchanged. Shared CI timing and Python allocation only; no external review or dedicated attestation."),indent=2))
if __name__=="__main__":main()

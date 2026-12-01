"""Compare separate installed wheels with deterministic public/session outputs."""
import argparse,hashlib,json,random,sys
from dataclasses import asdict
# Only the frozen reference environment imports its historical module.
# The candidate environment imports the sole current public namespace.
import importlib
module = "qcontract_v0_preview" if "--frozen-reference" in sys.argv else "qcontract"
q = importlib.import_module(module)
Circuit,Observable,transition,state_eigen,verify = (q.Circuit,q.Observable,q.transition,q.state_eigen,q.verify)
ContractIR = importlib.import_module(module+".contracts").ContractIR
canonical = importlib.import_module(module+".models").canonical
image = importlib.import_module(module+".wide_clifford").image
pr = importlib.import_module(module+".portable_report")
pc = importlib.import_module(module+".portable_clifford")
VerificationSession = importlib.import_module(module+".next_session").VerificationSession

def sha(raw):return hashlib.sha256(raw).hexdigest()
def run(seed,cases):
    rng=random.Random(seed);out=[]
    for case in range(cases):
        n=rng.choice((1,2,8,64,512,1024));g=rng.choice((0,1,2,7,16,64));k=rng.choice((1,2,8))
        c=Circuit(n)
        for _ in range(g):
            gate=rng.choice(("h","s","sdg","x","z")+(("cx",) if n>1 else ()))
            w=rng.randrange(n);c.append(gate,*((w,(w+1+rng.randrange(n-1))%n) if gate=="cx" else (w,)))
        if case%11==0:c.t(0)
        p=c.snapshot();claims=[]
        for i in range(k):
            o=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2))
            b=image(p,o).image or o
            if i%2:b=Observable(n,b.x,b.z,b.sign^1)
            name=f"row-{i}-é-漢-🙂"
            claims.append(transition(name,before=b,after=o) if i%3!=0 else state_eigen(name,observable=o))
        plan=ContractIR(n,tuple(claims));session=VerificationSession()
        for work,ew in ((2_000_000,2_000_000),(max(1,g*k-1),max(1,g)),(1,1)):
            v=verify(p,plan,max_work=work)
            raw=pr._report_from_verdicts(p,plan,v,max_work=work,evidence_work=ew)
            checked=pr.check_report(p,plan,raw,max_work=work)
            item=dict(case=case,work=work,evidence_work=ew,sha=sha(raw),checked=asdict(checked),mutations=[])
            assert pr.make_report(p,plan,max_work=work,evidence_work=ew)==raw
            s=session.evaluate(p,plan,max_work=work,evidence=True)
            item["session"]=[asdict(pr.check_report(p,plan,s.wide_evidence,max_work=work)) if s.wide_evidence is not None else None,
                sha(s.wide_evidence) if s.wide_evidence is not None else None,[row.verdict for row in s.rows]]
            x=json.loads(raw);x["width"]=True
            bads=[raw+b" ",canonical(x),b'{"width":0,'+raw[1:]]
            for _ in range(2):
                pos=rng.randrange(len(raw));bads.append(raw[:pos]+bytes([rng.randrange(256)])+raw[pos+1:])
            for bad in bads:item["mutations"].append(asdict(pr.check_report(p,plan,bad,max_work=work)))
            for cl in claims:
                if cl.domain=="transition":
                    cert=pc.produce(p,cl,max_work=work)
                    if cert is not None:
                        item.setdefault("standalone",[]).append([sha(cert),asdict(pc.replay(p,cl,cert,max_work=work)),asdict(pc.replay(p,cl,cert+b" ",max_work=work))])
            out.append(item)
    return out
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--seed",type=int,required=True);a.add_argument("--cases",type=int,default=100);a.add_argument("--frozen-reference",action="store_true");x=a.parse_args()
    assert sys.version_info[:2]==(3,12)
    print(json.dumps(run(x.seed,x.cases),sort_keys=True,separators=(",",":")))

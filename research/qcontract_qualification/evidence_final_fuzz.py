"""Finite seeded differential checks, including unsupported and zero-gate programs."""
import argparse,hashlib,json,random,sys
from pathlib import Path
from qcontract_v0_preview import Circuit,Observable,transition,state_eigen,verify
from qcontract_v0_preview.contracts import ContractIR
from qcontract_v0_preview.models import canonical
from qcontract_v0_preview.wide_clifford import image
from qcontract_v0_preview import portable_report as pr
from evidence_prototype import incremental_report,structured_check
from qualify_evidence_boundaries import SHA
def main():
    a=argparse.ArgumentParser();a.add_argument("wheel");a.add_argument("--seed",type=int,required=True);a.add_argument("--cases",type=int,default=100);a=a.parse_args()
    assert hashlib.sha256(Path(a.wheel).read_bytes()).hexdigest()==SHA and sys.version_info[:2]==(3,12)
    rng=random.Random(a.seed);comparisons=mutations=empty=unsupported=0;statuses={}
    for case in range(a.cases):
        n=rng.choice((1,2,8,64,512,1024));g=rng.choice((0,1,2,7,16,64));k=rng.choice((1,2,8))
        c=Circuit(n)
        for i in range(g):
            gate=rng.choice(("h","s","sdg","x","z")+(("cx",) if n>1 else ()))
            w=rng.randrange(n);c.append(gate,*((w,(w+1+rng.randrange(n-1))%n) if gate=="cx" else (w,)))
        if case%11==0:c.t(0);unsupported+=1
        p=c.snapshot();empty+=int(not p.operations);claims=[]
        for i in range(k):
            o=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2))
            b=image(p,o).image or o
            if i%2:b=Observable(n,b.x,b.z,b.sign^1)
            name=f"row-{i}-é-漢-🙂"
            claims.append(transition(name,before=b,after=o) if i%3!=0 else state_eigen(name,observable=o))
        plan=ContractIR(n,tuple(claims))
        for work,ew in ((2_000_000,2_000_000),(max(1,g*k-1),max(1,g)),(1,1)):
            v=verify(p,plan,max_work=work)
            raw=pr._report_from_verdicts(p,plan,v,max_work=work,evidence_work=ew)
            for mode in (False,True):
                assert incremental_report(p,plan,v,max_work=work,evidence_work=ew,reuse_identity=mode)==raw;comparisons+=1
            b=pr.check_report(p,plan,raw,max_work=work)
            assert structured_check(p,plan,raw,max_work=work)==b;comparisons+=1
            statuses[b.status]=statuses.get(b.status,0)+1
            x=json.loads(raw);x["width"]=True
            for bad in (raw+b" ",canonical(x),b'{"width":0,'+raw[1:]):
                bb=pr.check_report(p,plan,bad,max_work=work)
                assert bb.status=="invalid" and structured_check(p,plan,bad,max_work=work)==bb;mutations+=1
            # Arbitrary mutations may still be valid/partial; compare, do not assume rejection.
            for _ in range(2):
                pos=rng.randrange(len(raw));bad=raw[:pos]+bytes([rng.randrange(256)])+raw[pos+1:]
                assert structured_check(p,plan,bad,max_work=work)==pr.check_report(p,plan,bad,max_work=work);mutations+=1
    print(json.dumps(dict(status="passed",seed=a.seed,cases=a.cases,comparisons=comparisons,mutation_comparisons=mutations,empty_programs=empty,unsupported_programs=unsupported,statuses=statuses,scope="Finite seeded differential tests; random mutations not necessarily invalid."),indent=2))
if __name__=="__main__":main()

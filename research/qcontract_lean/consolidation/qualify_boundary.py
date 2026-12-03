"""C02/C03 boundary controls from real frozen SDK, including one wire/empty."""
import copy
import hashlib
import json
import pathlib
from verify import request,run_requests
from qcontract.models import Observable,Operation,ProgramIR,canonical
from qcontract.contracts import Claim
from qcontract.portable_clifford import produce,replay
from qcontract.wide_clifford import image

def main():
    rows=[];expected=[];labels=[]
    def add(program,claim,cert,want,label):
        rows.append(request(program,claim,cert));expected.append(want);labels.append(label)
    counts={"pass":0,"fail":0}
    for gates in ((),("h",),("s",),("sdg",),("x",),("z",),("h","s","x","sdg","z")):
        p=ProgramIR(1,tuple(Operation(g,(0,)) for g in gates))
        for x in (0,1):
            for z in (0,1):
                for s in (0,1):
                    a=Observable(1,x,z,s)
                    good=image(p,a).image
                    for b in (good,Observable(1,good.x,good.z,good.sign^1)):
                        c=Claim("singleton","transition",a,b)
                        raw=produce(p,c);r=replay(p,c,raw)
                        assert r.status=="valid"
                        counts[r.verdict.lower()]+=1
                        add(p.to_json(),canonical(c.to_data()),raw,"valid:"+r.verdict,"singleton")
    p=ProgramIR(2,(Operation("cx",(0,1)),))
    a=Observable(2,1,0,0);b=image(p,a).image
    c=Claim("boundary","transition",a,b);raw=produce(p,c)
    prog=p.to_data();claim=c.to_data();cert=json.loads(raw)
    bad_programs=[]
    for field,value in (("width",0),("width",1025),("width",True),("wire_order","big-endian"),("schema","bad")):
        q=copy.deepcopy(prog);q[field]=value;bad_programs.append(q)
    for ops in ([{"gate":"cx","wires":[0,0]}],[{"gate":"cx","wires":[0,2]}],
                [{"gate":"t","wires":[0]}],[{"gate":"h","wires":[0,1]}],
                [{"gate":"h","wires":[True]}],[{"gate":"z","wires":[-1]}],
                [{"gate":"h","wires":[0],"extra":0}],[{"gate":"h","wires":[0]}]*4097):
        q=copy.deepcopy(prog);q["operations"]=ops;bad_programs.append(q)
    # Rebind certificate digest to malformed program to exercise admission,
    # rather than relying only on digest mismatch.
    for q in bad_programs:
        pb=canonical(q);v=copy.deepcopy(cert);v["program_digest"]=hashlib.sha256(pb).hexdigest()
        add(pb,canonical(claim),canonical(v),"invalid","program")
    bad_claims=[]
    for field,value in (("name",""),("name"," x"),("name","x "),("name","é"),("domain","state-eigen"),("name","x"*97)):
        q=copy.deepcopy(claim);q[field]=value;bad_claims.append(q)
    for field,value in (("x",4),("z",4),("sign",2),("sign",True),("width",1),("x",-1)):
        q=copy.deepcopy(claim);q["after"][field]=value;bad_claims.append(q)
    for q in bad_claims:
        v=copy.deepcopy(cert);v["claim"]=q
        add(p.to_json(),canonical(q),canonical(v),"invalid","claim")
    for row in ([4,0,0],[0,4,0],[0,0,2],[True,0,0],[0,0,-1],[0,0],[0,0,0,0]):
        v=copy.deepcopy(cert);v["trace"]=[row]
        add(p.to_json(),canonical(claim),canonical(v),"invalid","trace")
    got=run_requests(rows)
    assert got==expected,[(i,labels[i],x,y) for i,(x,y) in enumerate(zip(got,expected)) if x!=y][:20]
    result={"valid":sum(counts.values()),**counts,"invalid":expected.count("invalid"),
        "program_controls":len(bad_programs),"claim_controls":len(bad_claims),"trace_controls":7,
        "requests":len(rows),"scope":"ASCII Clifford subset; one-wire analytic image from SDK and independent Lean replay, not an exhaustive parser equivalence proof"}
    pathlib.Path("boundary-results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result)
if __name__=="__main__":main()

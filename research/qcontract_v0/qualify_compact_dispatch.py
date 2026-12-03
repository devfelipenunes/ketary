"""Exact parent parity of canonical compact dispatch, including malformed/unavailable.
The public byte boundary remains in both standalone and dispatcher APIs."""
import importlib.util,sys,json,random,time,statistics,pathlib,hashlib
from qcontract import Circuit,ContractIR,Observable,transition
from qcontract.models import canonical
from qcontract.wide_clifford import image
from qcontract.sdk_workflow import replay_evidence
from qcontract.compact_evidence import produce_compact,check_compact
from qcontract.specialized_evidence import produce_specialized
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def signature(r):return r.status,r.verdicts
def main():
    root=pathlib.Path(sys.argv[1]);ref=load("qcontract._reference_workflow",root/"sdk_workflow.py");rc=load("qcontract._reference_compact",root/"compact_evidence.py");ref.check_compact=rc.check_compact
    rng=random.Random(814031);rows=[];checks=0
    for n,d,count,interval in ((8,0,1,0),(8,100,1,0),(63,255,4,256),(64,1000,10,256),(256,1000,64,256),(1024,4096,64,0),(1024,4096,64,256)):
        c=Circuit(n)
        for _ in range(d):
            g=rng.choice(("h","s","sdg","x","z","cx"));c.append(g,*rng.sample(range(n),2 if g=="cx" else 1))
        p=c.snapshot();claims=[]
        for i in range(count):
            a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2));b=image(p,a).image;claims.append(transition("c"+str(i),before=Observable(n,b.x,b.z,b.sign^(i%2)),after=a))
        plan=ContractIR(n,tuple(claims));raw=produce_compact(p,plan,interval=interval);assert raw is not None
        variants=[raw,raw+b" ",b" "+raw,raw[:-1],b"{}",b"[]",b"null",b'{"schema":"qcontract.compact-clifford/v1","schema":"qcontract.compact-clifford/v1"}',raw.replace(b'"PASS"',b'"FAIL"',1),raw.replace(b'"interval":',b'"extra":0,"interval":',1),raw.replace(b'"interval":0',b'"interval":false'),None,bytearray(raw)]
        for key,value in (("program","0"*64),("contract","0"*64),("interval",True),("interval",255),("schema","unknown"),("rows",[])):
            obj=json.loads(raw);obj[key]=value;variants.append(canonical(obj))
        obj=json.loads(raw);obj["rows"][0]["points"].append([1,0,0,0]);variants.append(canonical(obj))
        for v in variants:
            for budget in (1,2_000_000):
                assert signature(ref.replay_evidence(p,plan,v,max_work=budget))==signature(replay_evidence(p,plan,v,max_work=budget));checks+=1
                a=rc.check_compact(p,plan,v,max_work=budget);b=check_compact(p,plan,v,max_work=budget)
                assert (a.status,a.verdicts,a.checked_steps)==(b.status,b.verdicts,b.checked_steps);checks+=1
        bad=Circuit.from_program(p).t(0).snapshot()
        for v in variants:
            assert signature(ref.replay_evidence(bad,plan,v))==signature(replay_evidence(bad,plan,v));checks+=1
        special=produce_specialized(bad,plan)
        for v in (special,special+b" ",special[:-1]):
            assert signature(ref.replay_evidence(bad,plan,v))==signature(replay_evidence(bad,plan,v));checks+=1
        samples=[[],[]]
        for rep in range(7):
            for i in ([0,1] if rep%2 else [1,0]):
                fn=(ref.replay_evidence,replay_evidence)[i];t=time.perf_counter_ns();r=fn(p,plan,raw);samples[i].append(time.perf_counter_ns()-t);assert r.status=="valid"
        med=[statistics.median(v) for v in samples];rows.append({"width":n,"gates":d,"claims":count,"interval":interval,"bytes":len(raw),"samples_ns":samples,"median_ns":med,"speedup":med[0]/med[1]})
    pathlib.Path(sys.argv[2]).write_text(json.dumps({"scope":"same canonical compact evidence and admission; matched parent; shared CI diagnostic","parent":"91da0bb50333eaa9d1a696fa2e04fbcf153032c9","checks":checks,"rows":rows},indent=2)+"\n",encoding="utf-8")
    print({"checks":checks,"cells":len(rows)})
if __name__=="__main__":main()

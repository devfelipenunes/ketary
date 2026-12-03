"""Same public SDK lifecycle on frozen and candidate installed wheels."""
import json,sys,pathlib,random,statistics,time,hashlib
from qcontract import Circuit,ContractIR,Observable,transition,ExecutionPolicy
from qcontract.sdk_workflow import bind,SDKPolicy
from qcontract.models import canonical
from qcontract.wide_clifford import image
def main():
    rng=random.Random(81110);rows=[];controls=0
    for n,d,count in ((8,100,1),(8,100,10),(64,1000,10),(256,1000,64),(1024,4096,64)):
        c=Circuit(n)
        for _ in range(d):
            g=rng.choice(("h","s","sdg","x","z","cx"));c.append(g,*rng.sample(range(n),2 if g=="cx" else 1))
        p=c.snapshot()
        claims=[]
        for i in range(count):
            a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2));b=image(p,a).image
            claims.append(transition("c"+str(i),before=b,after=a))
        plan=ContractIR(n,tuple(claims));flow=bind(plan,policy=SDKPolicy(portable=True))
        r=flow.verify(p);r.require(portable=True);assert flow.replay(p,r.evidence).established
        assert not flow.replay(p,r.evidence+b" ").established;controls+=1
        mutant=Circuit.from_program(p).x(0).snapshot();assert not flow.replay(mutant,r.evidence).established;controls+=1
        def full():
            f=bind(ContractIR(n,tuple(claims)),policy=SDKPolicy(portable=True))
            report=f.verify(p);report.require(portable=True);assert f.replay(p,report.evidence).established
        routes={"bind":lambda:bind(plan),"verify":lambda:flow.verify(p),"replay":lambda:flow.replay(p,r.evidence),"full_bind_verify_export_replay":full}
        if n==8:
            # Same admitted numerical policy, explicit verified execution.
            policy=ExecutionPolicy(max_support=256,max_work=1_000_000)
            def run():return flow.run(p,execution_policy=policy)
            run();routes["verified_run"]=run
        samples={k:[] for k in routes}
        for f in routes.values():f()
        for _ in range(7):
            order=list(routes);rng.shuffle(order)
            for k in order:
                t=time.perf_counter_ns();routes[k]();samples[k].append(time.perf_counter_ns()-t)
        rows.append({"width":n,"gates":d,"claims":count,"program":p.digest,"contract":plan.digest,"evidence_sha256":hashlib.sha256(r.evidence).hexdigest(),"verdicts":[v.verdict for v in r.rows],"samples_ns":samples,"median_ns":{k:statistics.median(v) for k,v in samples.items()}})
    pathlib.Path(sys.argv[1]).write_text(json.dumps({"scope":"installed core SDK bind/verify/export/replay; verified numerical run only width 8; no hardware or preparation timing","controls":controls,"rows":rows},indent=2)+"\n")
if __name__=="__main__":main()

"""Exploratory matched phase profiling, frozen runtime; not dedicated-host evidence."""
import cProfile, json, pstats, random, statistics, time
from pathlib import Path
from review_benchmark_matrix import prepare
from qcontract import ContractIR,transition
from qcontract.models import ProgramIR,Operation
from qcontract.sdk_workflow import bind,SDKPolicy
from qcontract.qiskit_adapter import to_qiskit

def pct95(a):return sorted(a)[max(0,(95*len(a)+99)//100-1)]
def run():
    rows=[]
    for n,count,pairs in ((8,1,0),(64,8,32),(256,32,32),(1024,64,32)):
        p=ProgramIR(n,tuple([Operation("h",(0,))]* (2*pairs)+[Operation("h",(0,))]+[Operation("cx",(0,i)) for i in range(1,n)]))
        def label(wires):
            s=["I"]*n
            for w in wires:s[n-1-w]="Z"
            return "".join(s)
        intent=ContractIR(n,tuple([transition("x",before=label((0,)),after="X"*n)]+[transition(str(i),before=label((i,)),after=label((0,i))) for i in range(1,count)]))
        portable=bind(intent);plain=bind(intent,policy=SDKPolicy(portable=False))
        r=portable.verify(p).require(portable=True)
        assert plain.verify(p).accepted and portable.replay(p,r.evidence).established
        m=ProgramIR(n,p.operations+(Operation("z",(0,)),))
        assert not portable.verify(m).accepted and not plain.verify(m).accepted
        tasks={"program_digest":lambda:p.digest,"contract_digest":lambda:intent.digest,
               "bind":lambda:bind(intent),"nonportable_verify":lambda:plain.verify(p),
               "portable_verify":lambda:portable.verify(p),"replay":lambda:portable.replay(p,r.evidence),
               "export":lambda:to_qiskit(p)}
        rng=random.Random(42);raw={k:[] for k in tasks}
        for f in tasks.values():f()
        for _ in range(11):
            keys=list(tasks);rng.shuffle(keys)
            for k in keys:
                t=time.perf_counter_ns();tasks[k]();raw[k].append(time.perf_counter_ns()-t)
        pr=cProfile.Profile();pr.runcall(tasks["portable_verify"]);stats=pstats.Stats(pr)
        hot=sorted(stats.stats.items(),key=lambda x:x[1][2],reverse=True)[:10]
        rows.append({"width":n,"claims":count,"gates":len(p.operations),"program":p.digest,"contract":intent.digest,
            "evidence_bytes":len(r.evidence),"raw_ns":raw,"median_ns":{k:statistics.median(v) for k,v in raw.items()},
            "p95_ns":{k:pct95(v) for k,v in raw.items()},
            "profile_top_exclusive":[{"file":Path(k[0]).name,"line":k[1],"function":k[2],"self_seconds":v[2],"cumulative_seconds":v[3]} for k,v in hot]})
    Path("quality-performance.json").write_text(json.dumps({"rows":rows,"mode":"shared_runner_exploratory","scope":"separate phase timings, overlapping work not additive; 11 repeats, p95 nearest rank; no optimization or dedicated-host result"},indent=2))
    print({"cells":len(rows),"controls":"PASS"})
if __name__=="__main__":run()

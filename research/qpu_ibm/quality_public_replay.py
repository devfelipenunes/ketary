"""Measure public path against detached, exact private sparse transpose candidate."""
import inspect,json,random,statistics,time
from pathlib import Path
from unittest.mock import patch
from qcontract import ContractIR,transition
from qcontract.models import ProgramIR,Operation,canonical
from qcontract.sdk_workflow import bind,SDKPolicy
from qcontract import portable_clifford as pc,compact_evidence as ce

def candidate():
    old=inspect.getsource(pc._table_replay_admitted)
    anchor='''        for j in range(n):
            if x>>j&1:xs[j]|=bit
            if z>>j&1:zs[j]|=bit'''
    replacement='''        for mask,out in ((x,xs),(z,zs)):
            if mask.bit_count() <= n//4:
                while mask:
                    low=mask&-mask;out[low.bit_length()-1]|=bit;mask^=low
            else:
                for j in range(n):
                    if mask>>j&1:out[j]|=bit'''
    assert old.count(anchor)==1
    ns=dict(vars(pc));exec(compile(old.replace(anchor,replacement),"<trusted-research-candidate>","exec"),ns)
    return ns[pc._table_replay_admitted.__name__]

def main():
    fn=candidate();rng=random.Random(42);rows=[]
    for n,m in ((64,8),(256,32),(1024,64)):
        p=ProgramIR(n,tuple([Operation("h",(0,))]+[Operation("cx",(0,i)) for i in range(1,n)]))
        def label(wires):
            s=["I"]*n
            for w in wires:s[n-1-w]="Z"
            return "".join(s)
        plan=ContractIR(n,tuple([transition("x",before=label((0,)),after="X"*n)]+[transition(str(i),before=label((i,)),after=label((0,i))) for i in range(1,m)]))
        mutant=ProgramIR(n,p.operations+(Operation("z",(0,)),))
        for interval in (0,256):
            w=bind(plan,policy=SDKPolicy(interval=interval))
            report=w.verify(p).require(portable=True);raw=report.evidence
            baseline=w.replay(p,raw);negative=w.verify(mutant)
            assert baseline.established and not negative.accepted
            obj=json.loads(raw);obj["rows"][0]["verdict"]="FAIL";tampered=canonical(obj)
            controls=(w.replay(p,tampered),w.replay(mutant,raw),bind(plan,policy=SDKPolicy(max_work=n*m-1)).replay(p,raw))
            assert all(not v.established for v in controls)
            with patch.object(ce,"_table_replay_admitted",fn):
                assert w.verify(p)==report and w.replay(p,raw)==baseline and w.verify(mutant)==negative
                assert (w.replay(p,tampered),w.replay(mutant,raw),bind(plan,policy=SDKPolicy(max_work=n*m-1)).replay(p,raw))==controls
            tasks={"verify":lambda:w.verify(p),"replay":lambda:w.replay(p,raw)}
            samples={k:{a:[] for a in ("baseline","candidate")} for k in tasks}
            for _ in range(21):
                order=[(k,a) for k in tasks for a in ("baseline","candidate")];rng.shuffle(order)
                for k,a in order:
                    with patch.object(ce,"_table_replay_admitted",fn if a=="candidate" else pc._table_replay_admitted):
                        t=time.perf_counter_ns();tasks[k]();samples[k][a].append(time.perf_counter_ns()-t)
            med={k:{a:statistics.median(s) for a,s in v.items()} for k,v in samples.items()}
            rows.append({"width":n,"claims":m,"interval":interval,"program":p.digest,"contract":plan.digest,"evidence_bytes":len(raw),"samples_ns":samples,"medians_ns":med,"reductions":{k:1-v["candidate"]/v["baseline"] for k,v in med.items()},"parity":"PASS"})
    Path("quality-public-replay.json").write_text(json.dumps({"rows":rows,"scope":"shared CI, detached trusted callable patched only within research process; byte, verdict, identity, tamper and quota parity; not promoted"},indent=2))
    print(json.dumps([{"width":r["width"],"interval":r["interval"],"reductions":r["reductions"]} for r in rows]))
if __name__=="__main__":main()

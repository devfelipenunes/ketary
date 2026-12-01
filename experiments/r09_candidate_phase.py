"""All-clean-input phase-gadget equivalence and native shared-reference batching."""
import json,random,sys,time,statistics,hashlib
from pathlib import Path
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator
from qcontract import Circuit,ContractIR,verify
from qcontract.domains import NamedDomain,Reference,CleanInput,RelativeAction,Equivalent
from qcontract.bridge import preparation_inventory

def programs(w,a,b,c,wrong=False,dirty=False):
    ref=Circuit(w).cx(a,b).t(b).cx(a,b).snapshot()
    qref=QuantumCircuit(w);qref.cx(a,b);qref.t(b);qref.cx(a,b)
    source=Circuit(w);q=QuantumCircuit(w)
    ops=[("cx",a,c),("cx",b,c),("tdg" if wrong else "t",c),("cx",b,c),("cx",a,c)]
    if dirty:ops.append(("x",c))
    for g,*ws in ops:getattr(source,g)(*ws);getattr(q,g)(*ws)
    return ref,source.snapshot(),Operator(qref).data,Operator(q).data,ops

def claims(w,ref,c):
    r=Reference(w,ref.digest)
    return (NamedDomain("clean",CleanInput((c,))),NamedDomain("logical-action",RelativeAction(r,(c,))),NamedDomain("full-strict",Equivalent(r,True)))

def oracle(w,c,u,v):
    clean=[i for i in range(1<<w) if not i&(1<<c)]
    dirty=[i for i in range(1<<w) if i&(1<<c)]
    ancilla=np.linalg.norm(v[np.ix_(dirty,clean)])<1e-9
    a=u[:,clean];b=v[:,clean];phase=np.vdot(a,b)/len(clean)
    relative=abs(abs(phase)-1)<1e-9 and np.linalg.norm(b-phase*a)<1e-9
    strict=np.linalg.norm(u-v)<1e-9
    return ["PASS" if x else "FAIL" for x in (ancilla,relative,strict)]

def main(out,seed):
    rng=random.Random(seed);rows=[];bench=[];repairs=[];total_attempts=0
    for i in range(30):
        w=rng.randint(3,6);a,b,c=rng.sample(range(w),3)
        ref,good,u,v,ops=programs(w,a,b,c)
        plan=ContractIR(w,claims(w,ref,c));refs={ref.digest:ref}
        for wrong,dirty in ((False,False),(True,False),(False,True),(True,True)):
            _,p,u,v,ops=programs(w,a,b,c,wrong,dirty)
            want=oracle(w,c,u,v)
            assert want==(["PASS","PASS","FAIL"] if not wrong and not dirty else ["PASS","FAIL","FAIL"] if wrong and not dirty else ["FAIL","FAIL","FAIL"])
            verdicts=verify(p,plan,engine="native",references=refs)
            got=[r.status for r in verdicts]
            # Qualified strict packed unitary route (qualified30.py):
            # width <= 5 and <=1536 packed bytes per program. Keep
            # independent mathematical truth separate from admission.
            admitted=want[:2]+(["UNSUPPORTED"] if w>5 else want[2:])
            if got!=admitted:
                print(json.dumps({"schema":"qcontract.r05-native-mismatch/v1","id":f"{i}:{int(wrong)}:{int(dirty)}","width":w,"wires":[a,b,c],"ops":ops,"mathematical_expected":want,"admission_expected":admitted,"observed":got,"details":[str(r.detail) for r in verdicts]}),flush=True)
            rows.append({"id":f"{i}:{int(wrong)}:{int(dirty)}","width":w,"wires":[a,b,c],"ops":ops,"mathematical_expected":want,"admission_expected":admitted,"observed":got,"passed":admitted==got})
        # Correct the two independent defects with bounded explicit edits.
        # Full-register strict equality is a diagnostic, not required.
        required=ContractIR(w,plan.claims[:2]);attempts=0;accepted=None
        for wrong,dirty in ((True,True),(False,True),(True,False),(False,False)):
            attempts+=1;_,p,_,_,_=programs(w,a,b,c,wrong,dirty)
            if all(r.status=="PASS" for r in verify(p,required,engine="native",references=refs)):
                accepted=p.digest;break
        assert attempts==4 and accepted==good.digest
        repairs.append({"id":i,"attempts":attempts,"digest":accepted})
        # Same current program and repeated reference, same per-claim quota;
        # compare batches with separate calls, not cached native internals.
        for n in (2,8,16):
            spec=RelativeAction(Reference(w,ref.digest),(c,))
            batch=ContractIR(w,tuple(NamedDomain(f"relative-{j}",spec) for j in range(n)))
            singles=[ContractIR(w,(x,)) for x in batch.claims];quota=20_000
            inv=preparation_inventory(good,batch,references=refs)
            assert inv["distinct_references"]==1 and inv["reference_operations"]==len(ref.operations)
            def separate():
                return tuple(r.status for s in singles for r in verify(good,s,engine="native",references=refs,max_work=quota))
            def together():
                return tuple(r.status for r in verify(good,batch,engine="native",references=refs,max_work=quota*n))
            assert separate()==together()==("PASS",)*n
            samples=[]
            for k in range(7):
                funcs={"separate":separate,"batch":together};order=list(funcs);rng.shuffle(order);sample={}
                for key in order:
                    t=time.perf_counter_ns();r=funcs[key]();sample[key]=time.perf_counter_ns()-t
                    assert r==("PASS",)*n
                samples.append(sample)
            bench.append({"id":i,"width":w,"claims":n,"quota_per_claim":quota,"distinct_references":1,"median_ratio":statistics.median(x["separate"]/x["batch"] for x in samples),"samples":samples})
        # A digest-bound reference cannot be silently replaced.
        for references in ({},{ref.digest:Circuit(w).x(a).snapshot()}):
            try:verify(good,required,engine="native",references=references)
            except ValueError:pass
            else:raise AssertionError("invalid reference admitted")
    report={"schema":"qcontract.r05-native-batch/v1","cases":len(rows),"passed":sum(r["passed"] for r in rows),"verdicts":3*len(rows),"resolved":sum(v in ("PASS","FAIL") for r in rows for v in r["observed"]),"unsupported":sum(v=="UNSUPPORTED" for r in rows for v in r["observed"]),"wrong_resolved":sum(g in ("PASS","FAIL") and g!=e for r in rows for g,e in zip(r["observed"],r["mathematical_expected"],strict=True)),"repairs":repairs,"invalid_reference_controls":60,"benchmarks":bench,"median_ratio_by_claims":{str(n):statistics.median(r["median_ratio"] for r in bench if r["claims"]==n) for n in (2,8,16)},"scope":"30 remapped phase-gadget workloads; 120 variants; matrix oracle all clean columns; repeated named mathematical obligations isolate shared reference prep, not diverse workload or native-cache feature; deterministic repair not independent agents; shared CI"}
    report["seed"]=seed
    report["candidate"]="3c89fb1299fbbf49541a12b6eaed21caf08b8cc3"
    Path(out).with_suffix(".jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf-8")
    for r in rows:print("R09_CASE "+json.dumps(r),flush=True)
    Path(out).with_suffix(".mismatches.json").write_text(json.dumps([r for r in rows if not r["passed"]]))
    Path(out).write_text(json.dumps(report));print(json.dumps({k:v for k,v in report.items() if k not in ("rows","repairs","benchmarks")}));assert all(r["passed"] for r in rows) and report["wrong_resolved"]==0 and report["unsupported"]>0
if __name__=="__main__":main(sys.argv[1],int(sys.argv[2]))

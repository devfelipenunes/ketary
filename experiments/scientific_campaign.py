"""Reproducible authored scientific campaign; no external-study claims."""
import argparse, hashlib, json, random, statistics, time, platform, sys
from collections import Counter
from pathlib import Path
import numpy as np
from qcontract import Circuit, Observable, ContractIR, state_eigen, transition, verify
from qcontract.portable_report import make_report, check_report
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector, Pauli
from importlib.metadata import version

def digest(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def gates(r,w,n):
    out=[]
    for _ in range(n):
        g=r.choice(("h","s","sdg","x","z","cx") if w>1 else ("h","s","sdg","x","z"))
        a=r.randrange(w)
        out.append((g,a,r.choice([b for b in range(w) if b!=a])) if g=="cx" else (g,a))
    return out

def program(w,ops):
    c=Circuit(w)
    for g,*a in ops:getattr(c,g)(*a)
    return c.snapshot()

def qiskit_program(w,ops):
    c=QuantumCircuit(w)
    for g,*a in ops:getattr(c,g)(*a)
    return c

def state_plan(w,label):
    return ContractIR(w,(state_eigen("target",observable=Observable.from_label(label)),))

def transition_plan(w,label):
    o=Observable.from_label(label)
    return ContractIR(w,(transition("identity",before=o,after=o),))

def oracle(w,ops,label):
    # Independent little-endian dense simulation; not SDK internals.
    v=np.zeros(1<<w,dtype=np.complex128);v[0]=1
    idx=np.arange(len(v))
    for g,a,*tail in ops:
        bit=1<<a
        if g=="x":v=v[idx^bit]
        elif g=="z":v=v*np.where(idx&bit,-1,1)
        elif g in ("s","sdg"):v=v*np.where(idx&bit,1j if g=="s" else -1j,1)
        elif g=="h":
            lo=idx[(idx&bit)==0];hi=lo|bit
            x=v[lo].copy();y=v[hi].copy()
            v[lo]=(x+y)/np.sqrt(2);v[hi]=(x-y)/np.sqrt(2)
        elif g=="cx":
            dest=idx^np.where(idx&bit,1<<tail[0],0);v=v[dest]
        else:raise ValueError(g)
    negative=label.startswith("-");lab=label.lstrip("-")
    mask=0;phase=np.ones(len(v),dtype=np.complex128)
    for k,ch in enumerate(reversed(lab)):
        bit=1<<k
        if ch in "XY":mask|=bit
        if ch in "YZ":phase*=np.where(idx&bit,-1,1)
        if ch=="Y":phase*=1j
    expectation=np.vdot(v[idx^mask],v*phase)*(-1 if negative else 1)
    assert abs(expectation.imag)<1e-9
    val=float(expectation.real)
    assert min(abs(val-x) for x in (-1,0,1))<1e-8
    return "PASS" if abs(val-1)<1e-8 else "FAIL"

def q_oracle(c,label):
    val=Statevector.from_instruction(c).expectation_value(Pauli(label.lstrip("-")))
    if label.startswith("-"):val=-val
    return "PASS" if abs(val-1)<1e-8 else "FAIL"

def observed(p,c,engine="wide-clifford"):
    return verify(p,c,engine=engine)[0].status

def label_for(r,w):
    return r.choice(("", "-"))+"".join(r.choice("IXYZ") for _ in range(w))

def run(shard,out):
    r=random.Random(2026120100+shard); rows=[];counts=Counter();errors=[]
    def record(kind,i,case,expected,actual):
        ok=expected==actual
        row={"kind":kind,"id":f"{shard}:{kind}:{i}","case":case,"expected":expected,"actual":actual,"passed":ok}
        rows.append(row);counts[kind]+=1
        if not ok:errors.append(row)
    # 2,500 seeded random circuits per shard. Every case is checked by
    # a separate dense oracle; 500 additionally compare Qiskit and native.
    for i in range(2500):
        w=r.randint(1,6);ops=gates(r,w,r.randint(1,40));label=label_for(r,w)
        case={"width":w,"ops":ops,"label":label}
        p=program(w,ops);c=state_plan(w,label);want=oracle(w,ops,label)
        actual=observed(p,c)
        record("random",i,case,want,actual)
        if i<500:
            record("differential",i,case,[want,want],[q_oracle(qiskit_program(w,ops),label),observed(p,c,"native")])
    # 1,250 circuit mutations per shard, guaranteed exact positive before
    # inserting X on a measured wire. Inverse is constructed independently.
    inv={"s":"sdg","sdg":"s","h":"h","x":"x","z":"z","cx":"cx"}
    for i in range(1250):
        w=r.randint(1,6);ops=gates(r,w,r.randint(1,24));a=r.randrange(w)
        undo=[(inv[g],*ws) for g,*ws in reversed(ops)]
        label="".join("Z" if k==a else "I" for k in reversed(range(w)))
        good=ops+undo;bad=good+[("x",a)]
        c=state_plan(w,label)
        actual=[observed(program(w,good),c),observed(program(w,bad),c)]
        record("mutation",i,{"width":w,"ops":ops,"wire":a},["PASS","FAIL"],actual)
    # 500 tampered portable reports per shard. Always verify original
    # first; mutations must be rejected rather than merely unresolved.
    for i in range(500):
        w=r.randint(1,6);ops=gates(r,w,r.randint(1,18));label=label_for(r,w)
        p=program(w,ops);c=state_plan(w,label);raw=make_report(p,c)
        obj=json.loads(raw)
        mode=i%5
        if mode==0:obj["program"]="0"*64
        elif mode==1:obj["contract"]="0"*64
        elif mode==2:obj["width"]=w+1
        elif mode==3:obj["rows"][0]["status"]="FAIL" if obj["rows"][0]["status"]=="PASS" else "PASS"
        else:obj["schema"]="tampered"
        changed=json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
        record("adversarial",i,{"width":w,"ops":ops,"label":label,"mode":mode},["valid","invalid"],
               [check_report(p,c,raw).status,check_report(p,c,changed).status])
    for i in range(250):
        w=r.randint(1,6);ops=gates(r,w,r.randint(2,35));label=label_for(r,w)
        split=r.randrange(1,len(ops));p=program(w,ops[:split]).then(program(w,ops[split:]))
        c=transition_plan(w,label)
        actual=[p.digest==program(w,ops).digest,observed(p.then(p.adjoint()),c)]
        record("composition",i,{"width":w,"ops":ops,"label":label,"split":split},[True,"PASS"],actual)
    # 25 authored blocks × 3 approaches per shard, 300 scripted trials.
    # Frozen intent then positive, defective and equivalent variants.
    for i in range(25):
        w=r.randint(1,6);ops=gates(r,w,r.randint(1,16));a=r.randrange(w)
        good=ops+[(inv[g],*ws) for g,*ws in reversed(ops)]
        label="".join("Z" if k==a else "I" for k in reversed(range(w)))
        variants=[good,good+[("x",a)],good+[("x",a),("x",a)]]
        arms=list("ABC");r.shuffle(arms)
        for arm in arms:
            results=[];replay=[]
            if arm=="C":c=state_plan(w,label);frozen=c.digest
            for v in variants:
                if arm=="A":results.append(q_oracle(qiskit_program(w,v),label))
                else:
                    p=program(w,v)
                    if arm=="B":c=state_plan(w,label)
                    results.append(observed(p,c))
                    if arm=="C":
                        assert c.digest==frozen
                        raw=make_report(p,c);replay.append(check_report(p,c,raw).status)
            record("scripted-"+arm,i,{"width":w,"ops":ops,"wire":a},
                   [["PASS","FAIL","PASS"],["valid"]*3 if arm=="C" else []],[results,replay])
    # Matched warm in-process workload: same state predicate, both circuit
    # objects prepared before timing; verification vs dense statevector.
    bench=[]
    if shard==0:
        for w in (2,4,6,8,10):
            ops=[("h",0)]+[("cx",0,k) for k in range(1,w)]
            label="X"*w
            p=program(w,ops);c=state_plan(w,label);q=qiskit_program(w,ops)
            calls={"qcontract":lambda:observed(p,c),"qiskit":lambda:q_oracle(q,label)}
            for fn in calls.values():
                for _ in range(2):assert fn()=="PASS"
            samples=[]
            for i in range(21):
                row={}
                order=list(calls);r.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();result=calls[k]();elapsed=time.perf_counter_ns()-start
                    assert result=="PASS";row[k]=elapsed
                samples.append(row)
            bench.append({"width":w,"raw_ns":samples,"median_ns":{k:statistics.median(x[k] for x in samples) for k in calls}})
    result={"schema":"qcontract.scientific-campaign/v1","shard":shard,"seed":2026120100+shard,
            "candidate":"7caf237e39a25662c992eac75496a6aa4e20931a","python":sys.version,
            "platform":platform.platform(),"qiskit":version("qiskit"),"numpy":version("numpy"),
            "counts":dict(counts),"passed":len(rows)-len(errors),"failed":len(errors),
            "rows":rows,"benchmarks":bench,"actual_independent_agent_trials":0,
            "scope":"authored seeded cases; differential subset overlaps random; shared CI, no dedicated-host or independent usability claim"}
    out.write_text(json.dumps(result,separators=(",",":")),encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="rows"}))
    assert not errors,errors[:3]

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--shard",type=int,choices=range(4),required=True);a.add_argument("--output",type=Path,required=True)
    p=a.parse_args();run(p.shard,p.output)

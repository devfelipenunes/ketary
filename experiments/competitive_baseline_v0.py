"""Pre-DX baseline: matched verdicts on exact installed Alpha wheels.

Shared-runner exploratory measurements only. Same neutral input and output;
prepared and end-to-end routes separate. Preserve all outcomes and samples.
"""
import hashlib, importlib.metadata as md, json, os, platform, random, statistics, sys, time
from pathlib import Path
import numpy as np
import qcontract as qc
from _qcontract_native_api import Contract, prepare
from qiskit import QuantumCircuit
from qiskit.quantum_info import Clifford, PauliList
import stim
from mqt import qcec

GATES=("h","s","sdg","x","z","cx")
STIM={"h":"H","s":"S","sdg":"S_DAG","x":"X","z":"Z","cx":"CX"}
BUDGET=2_000_000
def require(ok,message):
    if not ok: raise RuntimeError(message)
def ops(n,gates,seed):
    r=random.Random(seed+n*1009+gates)
    return [(g,tuple(r.sample(range(n),2 if g=="cx" else 1))) for g in (r.choice(GATES) for _ in range(gates))]
def label(n,p,reverse):
    x,z,s=p
    return ("-" if s else "+")+"".join("IXZY"[((x>>i)&1)+2*((z>>i)&1)] for i in (reversed(range(n)) if reverse else range(n)))
def qcirc(n,o):
    c=QuantumCircuit(n)
    for g,w in o:getattr(c,g)(*w)
    return c
def scirc(n,o):
    c=stim.Circuit();c.append("I",[n-1])
    for g,w in o:c.append(STIM[g],list(w))
    return c
def mask(p):
    return (sum(int(v)<<i for i,v in enumerate(p.x)),sum(int(v)<<i for i,v in enumerate(p.z)),int(p.phase)//2)
def smask(p):
    require(p.sign in (1,-1),"non-Hermitian Stim result")
    return (sum(int(p[i] in (1,2))<<i for i in range(len(p))),sum(int(p[i] in (2,3))<<i for i in range(len(p))),int(p.sign==-1))
def fixture(n,o,seed):
    r=random.Random(seed);posts=[(r.getrandbits(n),r.getrandbits(n),r.randrange(2)) for _ in range(64)]
    inv=Clifford(qcirc(n,o)).adjoint()
    qimages=[mask(p) for p in PauliList([label(n,x,True) for x in posts]).evolve(inv,frame="s")]
    tab=stim.Tableau.from_circuit(scirc(n,o)).inverse()
    simages=[smask(tab(stim.PauliString(label(n,x,False)))) for x in posts]
    require(qimages==simages,"oracle disagreement")
    return tuple((p,(x,z,s^(j%2))) for j,(p,(x,z,s)) in enumerate(zip(posts,qimages)))
def factories(n,o,pairs):
    def core():
        c=qc.Circuit(n)
        for g,w in o:c.append(g,*w)
        p=c.snapshot()
        plan=qc.ContractIR(n,tuple(qc.transition("obligation-"+str(i),before=qc.Observable(n,*a),after=qc.Observable(n,*b)) for i,(b,a) in enumerate(pairs)))
        return lambda:tuple(x.status for x in qc.verify(p,plan,max_work=BUDGET))
    def native():
        p=prepare(qcirc(n,o));claims=tuple(Contract(requires=a,ensures=b) for b,a in pairs)
        return lambda:p.statuses(*claims,max_work=BUDGET)
    def native_reports():
        p=prepare(qcirc(n,o));claims=tuple(Contract(requires=a,ensures=b) for b,a in pairs)
        return lambda:tuple(r.status for r in p.verify(*claims,max_work=BUDGET))
    def qiskit():
        inv=Clifford(qcirc(n,o)).adjoint()
        posts=PauliList([label(n,b,True) for b,a in pairs]);pres=PauliList([label(n,a,True) for b,a in pairs])
        def run():
            got=posts.evolve(inv,frame="s")
            v=np.all(got.x==pres.x,axis=1)&np.all(got.z==pres.z,axis=1)&(got.phase==pres.phase)
            return tuple("PASS" if b else "FAIL" for b in v)
        return run
    def stim_route():
        tab=stim.Tableau.from_circuit(scirc(n,o)).inverse()
        posts=tuple(stim.PauliString(label(n,b,False)) for b,a in pairs)
        pres=tuple(stim.PauliString(label(n,a,False)) for b,a in pairs)
        return lambda:tuple("PASS" if tab(b)==a else "FAIL" for b,a in zip(posts,pres))
    return {"core_reports":core,"native_statuses":native,"native_reports":native_reports,"qiskit":qiskit,"stim":stim_route}
def measure(factories,expected,seed,reps):
    rows={k:{"setup_ns":[],"prepared_ns":[],"end_to_end_ns":[],"outcomes":[]} for k in factories}
    warm={k:f() for k,f in factories.items()}
    rng=random.Random(seed)
    for fn in warm.values():fn();fn()
    for i in range(reps):
        order=list(factories);rng.shuffle(order)
        for k in order:
            start=time.perf_counter_ns();fn=factories[k]();setup=time.perf_counter_ns()-start
            start=time.perf_counter_ns();cold=fn();query=time.perf_counter_ns()-start
            start=time.perf_counter_ns();hot=warm[k]();cached=time.perf_counter_ns()-start
            require(cold==hot and len(cold)==len(expected),"inconsistent route: "+k)
            require(all(a in ("PASS","FAIL","UNSUPPORTED","INCONCLUSIVE") for a in cold),"unknown status")
            row=rows[k];row["setup_ns"].append(setup);row["prepared_ns"].append(cached);row["end_to_end_ns"].append(setup+query);row["outcomes"].append(list(cold))
    for k,row in rows.items():
        row["correct_determinate"]=sum(a==b for a,b in zip(row["outcomes"][0],expected))
        row["wrong_determinate"]=sum(a in ("PASS","FAIL") and a!=b for a,b in zip(row["outcomes"][0],expected))
        row["unresolved"]=sum(a in ("UNSUPPORTED","INCONCLUSIVE") for a in row["outcomes"][0])
        row["consistent"]=all(x==row["outcomes"][0] for x in row["outcomes"])
        require(row["consistent"],"unstable outcome: "+k)
    return rows
def transition():
    rows=[]
    for n in (4,16,64):
        for gates in (64,512):
            for seed in (17,31):
                o=ops(n,gates,seed);pool=fixture(n,o,seed)
                for count in (1,8,32,64):
                    pairs=pool[:count];expected=tuple("PASS" if i%2==0 else "FAIL" for i in range(count))
                    rows.append({"width":n,"gates":gates,"seed":seed,"queries":count,"operations":o,"pairs":pairs,"expected":expected,"routes":measure(factories(n,o,pairs),expected,seed+count,9)})
    return rows
def equivalence():
    rows=[]
    for n in (2,4,8,16):
        for seed in (17,31,79):
            a=ops(n,4*n,seed)
            for case,tail,want in (("inverse-pair",[("s",(0,)),("sdg",(0,))],"PASS"),("global-phase",[("x",(0,)),("z",(0,)),("x",(0,)),("z",(0,))],"PASS"),("mutant",[("x",(0,))],"FAIL")):
                b=a+tail
                def native():
                    x,y=prepare(qcirc(n,a)),prepare(qcirc(n,b));claim=x.equivalent_to(y,strict=False)
                    return lambda:(x.check(claim,max_work=BUDGET).status,)
                def external():
                    x,y=qcirc(n,a),qcirc(n,b)
                    def run():
                        raw=qcec.verify(x,y,method="alternating",timeout=5).equivalence
                        v=str(raw).split(".")[-1].lower()
                        return ("PASS" if v in ("equivalent","equivalent_up_to_global_phase") else "FAIL" if v=="not_equivalent" else "INCONCLUSIVE",)
                    return run
                rows.append({"width":n,"seed":seed,"case":case,"source":a,"target":b,"expected":[want],"routes":measure({"native":native,"qcec":external},(want,),seed,5)})
    return rows
def main():
    mode=sys.argv[1];require(mode in ("transition","equivalence"),"suite")
    rows=transition() if mode=="transition" else equivalence()
    report={"schema":"qcontract.competitive-baseline/v1","scope":"same-host exploratory measurements, no formal assurance parity or general performance claim","suite":mode,"python":sys.version,"platform":platform.platform(),"affinity":sorted(os.sched_getaffinity(0)),"versions":{k:md.version(k) for k in ("qcontract-p02-core-local","qcontract-p02-native-local","qcontract-native-alpha-local","qiskit","stim","mqt.qcec","numpy")},"rows":rows}
    Path(sys.argv[2]).write_text(json.dumps(report,indent=2)+"\n")
    wrong=sum(v["wrong_determinate"] for r in rows for v in r["routes"].values())
    print(json.dumps({"rows":len(rows),"wrong_determinate":wrong,"unresolved":{k:sum(r["routes"][k]["unresolved"] for r in rows) for k in rows[0]["routes"]}}))
    require(not wrong,"incorrect determinate result")
if __name__=="__main__":main()

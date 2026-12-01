"""Balanced signed-state qualification and exact Clifford comparators."""
import argparse,json,random,statistics,time,platform,sys
from pathlib import Path
from importlib.metadata import version
import stim
from qiskit import QuantumCircuit
from qiskit.quantum_info import Clifford,Pauli
from qcontract import Observable,verify
from qcontract.wide_clifford import image
# Explicit experiment-directory import; SDK itself is installed from wheels.
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scientific_campaign import gates,program,qiskit_program,state_plan,q_oracle

NAMES={"h":"H","s":"S","sdg":"S_DAG","x":"X","z":"Z","cx":"CX"}
def stim_circuit(w,ops):
    c=stim.Circuit();c.append("I",[w-1])
    for g,*ws in ops:c.append(NAMES[g],ws)
    return c
def s_pauli(o):
    return stim.PauliString(("-" if o.sign else "+")+"".join(("I","X","Z","Y")[((o.x>>k)&1)+2*((o.z>>k)&1)] for k in range(o.width)))
def s_obs(p,w):
    assert p.sign in (1,-1)
    x=z=0
    for k in range(w):
        if p[k] in (1,2):x|=1<<k
        if p[k] in (2,3):z|=1<<k
    return Observable(w,x,z,int(p.sign==-1))
def label(o):
    return ("-" if o.sign else "")+"".join(("I","X","Z","Y")[((o.x>>k)&1)+2*((o.z>>k)&1)] for k in reversed(range(o.width)))
def flip(o):
    return Observable(o.width,o.x,o.z,1-o.sign)
def q_image(p,c):
    return p.evolve(c,frame="h")

def main(out):
    rng=random.Random(2026120199);rows=[];bench=[]
    for i in range(1000):
        w=rng.randint(1,8);ops=gates(rng,w,rng.randint(4,48));p=program(w,ops)
        t=stim.Tableau.from_circuit(stim_circuit(w,ops))
        z=Observable(w,0,rng.randrange(1,1<<w))
        good=s_obs(t(s_pauli(z)),w);bad=flip(good)
        q=qiskit_program(w,ops);cases=[]
        for o,want in ((good,"PASS"),(bad,"FAIL")):
            lab=label(o);c=state_plan(w,lab)
            actual=[verify(p,c)[0].status,verify(p,c,engine="native")[0].status,q_oracle(q,lab)]
            cases.append({"label":lab,"expected":want,"observed":actual,"passed":actual==[want]*3})
        rows.append({"id":i,"width":w,"ops":ops,"cases":cases})
    for w in (8,16,32,64,128,256):
        for family in ("ghz","random"):
            ops=[("h",0)]+[("cx",0,k) for k in range(1,w)] if family=="ghz" else gates(rng,w,4*w)
            p=program(w,ops);o=Observable(w,rng.getrandbits(w),rng.getrandbits(w),rng.randrange(2))
            sc=stim_circuit(w,ops);sp=s_pauli(o);st=stim.Tableau.from_circuit(sc).inverse()
            expected=s_obs(st(sp),w)
            def ours():
                r=image(p,o);assert r.status=="PASS";return r.image
            assert ours()==expected
            funcs={"qcontract":ours,"stim_cached":lambda:st(sp),"stim_build_query":lambda:stim.Tableau.from_circuit(sc).inverse()(sp)}
            if w<=64:
                qc=qiskit_program(w,ops);qp=Pauli(label(o));qt=Clifford(qc)
                assert Observable.from_label(q_image(qp,qt).to_label())==expected
                funcs.update(qiskit_cached=lambda:q_image(qp,qt),qiskit_build_query=lambda:q_image(qp,Clifford(qc)))
            for fn in funcs.values():
                for _ in range(2):fn()
            samples=[]
            for _ in range(21):
                order=list(funcs);rng.shuffle(order);row={}
                for k in order:
                    start=time.perf_counter_ns();result=funcs[k]();row[k]=time.perf_counter_ns()-start
                    if k=="qcontract":actual=result
                    elif k.startswith("stim"):actual=s_obs(result,w)
                    else:actual=Observable.from_label(result.to_label())
                    assert actual==expected
                samples.append(row)
            bench.append({"width":w,"family":family,"gates":len(ops),"matched":True,"raw_ns":samples,
                          "median_ns":{k:statistics.median(x[k] for x in samples) for k in funcs}})
    passed=sum(c["passed"] for r in rows for c in r["cases"])
    report={"schema":"qcontract.balanced-clifford/v1","seed":2026120199,"candidate":"7caf237e39a25662c992eac75496a6aa4e20931a",
            "python":sys.version,"platform":platform.platform(),"qiskit":version("qiskit"),"stim":version("stim"),
            "positive":1000,"negative":1000,"passed":passed,"rows":rows,"benchmarks":bench,
            "scope":"Stim generates valid signed observables, Qiskit dense oracle confirms each; cached and rebuild exact image paths compared separately; output conversion outside timing; shared runner, not dedicated-host evidence"}
    out.write_text(json.dumps(report,separators=(",",":")),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"}))
    assert passed==2000
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--output",type=Path,required=True);main(a.parse_args().output)

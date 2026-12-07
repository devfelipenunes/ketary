"""Extended benchmark: GHZ, fanout and graph-state circuit families.
Shared smoke never represents controlled-host measurements."""
import argparse, hashlib, json, os, random, statistics, subprocess, sys, time
from pathlib import Path
from review_dedicated_benchmark import environment
from qcontract import ContractIR, transition
from qcontract.models import ProgramIR, Operation
from qcontract.sdk_workflow import bind
from qcontract.qiskit_adapter import to_qiskit
from qiskit.quantum_info import Pauli
import stim

ARMS=("qiskit","stim_prepared","stim_cold","portable","replay")
def label(n,wires,axis):
    s=["I"]*n
    for w in wires:s[n-1-w]=axis
    return "".join(s)
def prepare(n,pairs,count,seed,family='ghz'):
    rng=random.Random(seed)
    padding=[]
    for _ in range(pairs):
        w=rng.randrange(n);g=rng.choice(("h","x","z"))
        padding.extend([Operation(g,(w,))]*2)
    if family=="ghz":
        body=[Operation("h",(0,))]+[Operation("cx",(0,i)) for i in range(1,n)]
        labels=[(label(n,(0,),"Z"),"X"*n)]+[(label(n,(i,),"Z"),label(n,(0,i),"Z")) for i in range(1,count)]
    elif family=="fanout":
        body=[Operation("cx",(0,i)) for i in range(1,n)]
        labels=[(label(n,(0,),"X"),"X"*n)]+[(label(n,(i,),"Z"),label(n,(0,i),"Z")) for i in range(1,count)]
    elif family=="graph_line":
        body=[Operation("h",(i,)) for i in range(n)]
        for i in range(n-1):
            body.extend((Operation("h",(i+1,)),Operation("cx",(i,i+1)),Operation("h",(i+1,))))
        labels=[]
        for i in range(count):
            # Graph-state generators X_i Z_neighbors, derived from CZ H^n.
            out=list(label(n,tuple(j for j in (i-1,i+1) if 0<=j<n),"Z"))
            out[n-1-i]="X"
            labels.append((label(n,(i,),"Z"),"".join(out)))
    else:raise ValueError("Unknown workload family")
    ops=tuple(padding)+tuple(body)
    p=ProgramIR(n,ops)
    intent=ContractIR(n,tuple(transition(f"claim-{i}",before=a,after=b) for i,(a,b) in enumerate(labels)))
    flow=bind(intent)
    qc=to_qiskit(p);sc=stim.Circuit()
    for o in ops:sc.append(o.gate.upper(),list(o.wires))
    qs=[(Pauli(a),Pauli(b)) for a,b in labels]
    ss=[(stim.PauliString(a[::-1]),stim.PauliString(b[::-1])) for a,b in labels]
    tab=sc.to_tableau()
    report=flow.verify(p).require(portable=True)
    def qcheck(c):return tuple(a.evolve(c,frame="s")==b for a,b in qs)
    def scheck(t):return tuple(t(a)==b for a,b in ss)
    def vcheck(program):return tuple(r.verdict=="PASS" for r in flow.verify(program).rows)
    assert all(qcheck(qc)) and all(scheck(tab)) and all(vcheck(p))
    assert flow.replay(p,report.evidence).established
    m=ProgramIR(n,ops+(Operation("z",(0,)),));ms=sc.copy();ms.append("Z",[0])
    expected=(False,)+(True,)*(count-1)
    assert qcheck(to_qiskit(m))==scheck(ms.to_tableau())==vcheck(m)==expected
    tasks={"qiskit":lambda:qcheck(qc),"stim_prepared":lambda:scheck(tab),
           "stim_cold":lambda:scheck(sc.to_tableau()),
           "portable":lambda:flow.verify(p),"replay":lambda:flow.replay(p,report.evidence)}
    return tasks,{"family":family,"width":n,"gates":len(ops),"padding_pairs":pairs,"claims":count,
                  "program":p.digest,"contract":intent.digest,"evidence_bytes":len(report.evidence)}
def peak():
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
def worker(config,arm):
    # Linux ru_maxrss is process-lifetime peak; includes import and setup.
    tasks,meta=prepare(*config)
    before=peak();tasks[arm]();after=peak()
    print(json.dumps({"arm":arm,"setup_peak_bytes":before,"whole_process_peak_bytes":after}))
def cell(config,repeats):
    tasks,meta=prepare(*config);rng=random.Random(config[3])
    for f in tasks.values():f()
    raw={k:[] for k in ARMS}
    for _ in range(repeats):
        order=list(ARMS);rng.shuffle(order)
        for k in order:
            t=time.perf_counter_ns();tasks[k]();raw[k].append(time.perf_counter_ns()-t)
    meta["raw_ns"]=raw;meta["median_ns"]={k:statistics.median(v) for k,v in raw.items()}
    meta["rss"]=[]
    if sys.platform=="linux":
        # Each arm uses a fresh process; common setup imports all competitors.
        for k in ARMS:
            cmd=[sys.executable,str(Path(__file__).resolve()),"--worker",json.dumps(config),"--arm",k]
            meta["rss"].append(json.loads(subprocess.check_output(cmd,text=True,timeout=180)))
    return meta
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--smoke",action="store_true");p.add_argument("--dedicated-host-ack",action="store_true")
    p.add_argument("--session",type=int,default=0);p.add_argument("--wheel",type=Path);p.add_argument("--expected-wheel-sha256")
    p.add_argument("--output",type=Path,default=Path("qpu-benchmark-matrix.json"))
    p.add_argument("--worker");p.add_argument("--arm",choices=ARMS)
    a=p.parse_args()
    if a.worker:
        if not a.arm or sys.platform!="linux":p.error("Linux worker and arm required")
        return worker(json.loads(a.worker),a.arm)
    if a.smoke==a.dedicated_host_ack:p.error("Select smoke or dedicated host")
    if not a.smoke:
        if sys.platform!="linux" or os.environ.get("GITHUB_ACTIONS")=="true":p.error("Dedicated Linux host required")
        if a.session not in (1,2,3) or not a.wheel or not a.expected_wheel_sha256:p.error("Session and reviewed wheel required")
        digest=hashlib.sha256(a.wheel.read_bytes()).hexdigest()
        if digest!=a.expected_wheel_sha256:p.error("Wheel hash mismatch")
    else:digest=None
    cfg=[(n,p,c,42,f) for f in ("ghz","fanout","graph_line") for n,p,c in ((2,0,1),(8,4,4))] if a.smoke else [(n,p,c,42+a.session,f) for f in ("ghz","fanout","graph_line") for n in (2,8,32,64,128,256,512,1024) for p in (0,32,256) for c in sorted({1,min(8,n),min(32,n)})]
    data={"mode":"shared_smoke" if a.smoke else "operator_attested_dedicated_host","session":a.session,
          "wheel_sha256":digest,"environment_before":environment(),"rows":[cell(x,3 if a.smoke else 30) for x in cfg],
          "environment_after":environment(),"limitations":"Three analytically specified Clifford circuit families; identity padding varies gate count but is not representative of arbitrary circuits. RSS includes common competitor imports and setup; peak is not incremental allocation. Portable and prepared query are different work. Wheel file hash does not alone attest the installed environment."}
    a.output.write_text(json.dumps(data,indent=2));print({"mode":data["mode"],"cells":len(cfg),"controls":"PASS"})
if __name__=="__main__":main()

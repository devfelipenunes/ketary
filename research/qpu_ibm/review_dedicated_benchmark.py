"""Matched signed-Pauli benchmark runner; shared smoke is not dedicated evidence."""
import argparse, hashlib, importlib.metadata as im, json, os, platform, random, statistics, subprocess, sys, time
from pathlib import Path
from qcontract import ContractIR, transition
from qcontract.models import ProgramIR, Operation
from qcontract.sdk_workflow import bind
from qcontract.qiskit_adapter import to_qiskit
from qiskit.quantum_info import Pauli, Clifford
from qcontract import Observable

def proc_text(path):
    try: return Path(path).read_text(encoding="utf-8").strip()
    except OSError: return None

def environment():
    return {"python":sys.version,"platform":platform.platform(),"processor":platform.processor(),
            "cpu_count":os.cpu_count(),"affinity":sorted(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else None,
            "load":list(os.getloadavg()) if hasattr(os,"getloadavg") else None,
            "cpu_governor":proc_text("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor"),
            "memory_info":proc_text("/proc/meminfo"),
            "versions":{k:im.version(k) for k in ("qcontract-p02-core-local","qiskit","numpy","stim")}}

def sample(n, repeats, seed, claim_count=1, layers=0):
    import stim
    rng=random.Random(seed)
    base=(Operation("h",(0,)),)+tuple(Operation("cx",(0,i)) for i in range(1,n))
    # Identity pairs vary gate counts without changing independently known GHZ images.
    extra=tuple(Operation("z",(i%n,)) for i in range(layers*n) for _ in range(2))
    p=ProgramIR(n,base+extra)
    claims=[]; pairs=[]
    for j in range(claim_count):
        if j%2==0:
            before=Observable(n,0,1);after=Observable(n,(1<<n)-1,0)
        else:
            i=1+(j//2)%(n-1)
            before=Observable(n,0,1<<i);after=Observable(n,0,1|(1<<i))
        claims.append(transition("ghz_"+str(j),before=before,after=after))
        # Explicit signs and wire order are derived independently from the masks.
        def label(o):
            return ("-" if o.sign else "")+"".join("IXZY"[((o.x>>i)&1)+2*((o.z>>i)&1)] for i in reversed(range(n)))
        pairs.append((label(before),label(after)))
    flow=bind(ContractIR(n,tuple(claims)))
    def stim_circuit(program):
        sc=stim.Circuit()
        for op in program.operations:sc.append(op.gate.upper(),list(op.wires))
        return sc
    qc=to_qiskit(p);sc=stim_circuit(p)
    tableau=sc.to_tableau();cliff=Clifford(qc)
    qp=[(Pauli(a),Pauli(b)) for a,b in pairs]
    sp=[(stim.PauliString(a[::-1]),stim.PauliString(b[::-1])) for a,b in pairs]
    def qcheck(tab):return tuple(a.evolve(tab,frame="s")==b for a,b in qp)
    def scheck(tab):return tuple(tab(a)==b for a,b in sp)
    report=flow.verify(p).require(portable=True)
    if not all(qcheck(cliff)) or not all(scheck(tableau)):raise RuntimeError("matched positive control")
    if not flow.replay(p,report.evidence).established:raise RuntimeError("replay")
    mutant=ProgramIR(n,p.operations+(Operation("z",(0,)),))
    expected=tuple(j%2==1 for j in range(claim_count))
    if qcheck(Clifford(to_qiskit(mutant)))!=expected or scheck(stim_circuit(mutant).to_tableau())!=expected:raise RuntimeError("matched negative oracle")
    if tuple(r.verdict=="PASS" for r in flow.verify(mutant).rows)!=expected:raise RuntimeError("matched negative QContract")
    tasks={"qiskit_prepared_pauli_check":lambda:qcheck(cliff),
           "qiskit_cold_pauli_check":lambda:qcheck(Clifford(to_qiskit(p))),
           "stim_prepared_pauli_check":lambda:scheck(tableau),
           "stim_cold_pauli_check":lambda:scheck(stim_circuit(p).to_tableau()),
           "qcontract_verify_portable":lambda:flow.verify(p),
           "qcontract_replay":lambda:flow.replay(p,report.evidence),
           "qcontract_export":lambda:to_qiskit(p)}
    for f in tasks.values():
        for _ in range(5):f()
    times={k:[] for k in tasks}
    for _ in range(repeats):
        order=list(tasks);rng.shuffle(order)
        for k in order:
            start=time.perf_counter_ns();tasks[k]();times[k].append(time.perf_counter_ns()-start)
    return {"width":n,"gates":len(p.operations),"claims":claim_count,"layers":layers,"program_digest":p.digest,"claim_digest":flow.verify(p).contract_digest,
            "evidence_bytes":len(report.evidence),"raw_ns":times,"median_ns":{k:statistics.median(v) for k,v in times.items()},
            "p95_ns":{k:sorted(v)[max(0,(95*len(v)+99)//100-1)] for k,v in times.items()}}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--smoke",action="store_true")
    p.add_argument("--dedicated-host-ack",action="store_true")
    p.add_argument("--wheel",type=Path)
    p.add_argument("--expected-wheel-sha256")
    p.add_argument("--session",type=int,default=0)
    p.add_argument("--output",type=Path,default=Path("qpu-benchmark-runner.json"))
    a=p.parse_args()
    if a.smoke==a.dedicated_host_ack:p.error("Select smoke OR explicitly authorized dedicated host")
    if not a.smoke:
        if os.environ.get("GITHUB_ACTIONS")=="true":p.error("GitHub shared runner is not dedicated")
        if not a.wheel or not a.expected_wheel_sha256 or a.session not in (1,2,3):p.error("Provide audited wheel hash and independent session 1–3")
        actual=hashlib.sha256(a.wheel.read_bytes()).hexdigest()
        if actual!=a.expected_wheel_sha256:p.error("Wheel hash mismatch")
    else:actual=None
    widths=(2,8) if a.smoke else (2,8,32,64,128,256,512,1024)
    repeats=5 if a.smoke else 30
    data={"mode":"shared_smoke" if a.smoke else "operator_attested_dedicated_host",
          "wheel_sha256":actual,"session":a.session,"environment_before":environment(),
          "rows":[sample(n,repeats,42+a.session,k,layer) for n in widths for k in ((1,8) if a.smoke else (1,8,32,64)) for layer in ((0,1) if a.smoke else (0,2,8))],"environment_after":environment(),
          "limitations":"GHZ signed properties with repeated predicates explicitly counted as claims, identity pairs vary gate count, cold and warm Qiskit/Stim separated. QContract portable verification includes additional evidence. Dedicated mode requires operator attestation, not independent proof of exclusive host. Isolated RSS remains unmeasured; shared smoke is not a dedicated benchmark."}
    a.output.write_text(json.dumps(data,indent=2))
    print({"mode":data["mode"],"widths":list(widths),"repeats":repeats,"controls":"PASS"})
if __name__=="__main__":main()

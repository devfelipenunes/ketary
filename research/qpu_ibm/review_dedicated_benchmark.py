"""Matched signed-Pauli benchmark runner; shared smoke is not dedicated evidence."""
import argparse, hashlib, importlib.metadata as im, json, os, platform, random, statistics, subprocess, sys, time
from pathlib import Path
from qcontract import ContractIR, transition
from qcontract.models import ProgramIR, Operation
from qcontract.sdk_workflow import bind
from qcontract.qiskit_adapter import to_qiskit
from qiskit.quantum_info import Pauli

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

def sample(n, repeats, seed):
    import stim
    rng=random.Random(seed)
    p=ProgramIR(n,(Operation("h",(0,)),)+tuple(Operation("cx",(0,i)) for i in range(1,n)))
    claim=transition("ghz",before="I"*(n-1)+"Z",after="X"*n)
    flow=bind(ContractIR(n,(claim,)))
    qc=to_qiskit(p)
    before=Pauli("I"*(n-1)+"Z");after=Pauli("X"*n)
    sc=stim.Circuit()
    sc.append("H",[0])
    for i in range(1,n):sc.append("CX",[0,i])
    tableau=sc.to_tableau()
    sb=stim.PauliString("Z"+"_"*(n-1))
    sa=stim.PauliString("X"*n)
    report=flow.verify(p).require(portable=True)
    if before.evolve(qc,frame="s")!=after or tableau(sb)!=sa: raise RuntimeError("Matched positive control")
    if not flow.replay(p,report.evidence).established: raise RuntimeError("Replay")
    mutant=ProgramIR(n,p.operations+(Operation("z",(0,)),))
    mq=to_qiskit(mutant);ms=sc.copy();ms.append("Z",[0])
    if flow.verify(mutant).accepted or before.evolve(mq,frame="s")==after or ms.to_tableau()(sb)==sa: raise RuntimeError("Matched negative control")
    tasks={"qiskit_pauli_check":lambda:before.evolve(qc,frame="s")==after,
           "stim_prepared_pauli_check":lambda:tableau(sb)==sa,
           "stim_prepare_tableau":lambda:sc.to_tableau(),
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
    return {"width":n,"program_digest":p.digest,"claim_digest":flow.verify(p).contract_digest,
            "evidence_bytes":len(report.evidence),"raw_ns":times,"median_ns":{k:statistics.median(v) for k,v in times.items()}}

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
          "rows":[sample(n,repeats,42+a.session) for n in widths],"environment_after":environment(),
          "limitations":"One GHZ property per width, warmed calls; Stim prepared query excludes tableau setup which is separately measured. QContract portable verification includes additional evidence. Dedicated mode requires operator attestation, not independent proof of exclusive host. RSS and varied gate/claim counts not yet measured."}
    a.output.write_text(json.dumps(data,indent=2))
    print({"mode":data["mode"],"widths":list(widths),"repeats":repeats,"controls":"PASS"})
if __name__=="__main__":main()

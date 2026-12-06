"""Deterministic exact-property comparisons and exploratory classical timing."""
import json, platform, random, statistics, time
from pathlib import Path
from qcontract import ContractIR, transition
from qcontract.models import ProgramIR, Operation
from qcontract.sdk_workflow import bind
from qcontract.qiskit_adapter import to_qiskit
from qiskit.quantum_info import Pauli, Statevector

def plan(n):
    return bind(ContractIR(n,(transition("x-parity",before="I"*(n-1)+"Z",after="X"*n),)))

def oracle(qc,n):
    return Pauli("I"*(n-1)+"Z").evolve(qc,frame="s")==Pauli("X"*n)

def make(n):
    return ProgramIR(n,(Operation("h",(0,)),)+tuple(Operation("cx",(0,i)) for i in range(1,n)))

def variants(p):
    ops=p.operations
    yield "baseline",p
    for i in range(len(ops)):
        yield "delete",ProgramIR(p.width,ops[:i]+ops[i+1:])
        yield "duplicate",ProgramIR(p.width,ops[:i]+(ops[i],)+ops[i:])
    for i in range(len(ops)+1):
        for w in range(p.width):
            for g in ("x","z","h","s","sdg"):
                yield "insert-"+g,ProgramIR(p.width,ops[:i]+(Operation(g,(w,)),)+ops[i:])
    for i,op in enumerate(ops):
        if op.gate=="cx":
            yield "reverse-cx",ProgramIR(p.width,ops[:i]+(Operation("cx",op.wires[::-1]),)+ops[i+1:])

def evaluate():
    rows=[]
    for n in (2,3,5,8):
        flow=plan(n)
        baseline=to_qiskit(make(n))
        ideal=Statevector.from_instruction(baseline)
        seen=set()
        for kind,p in variants(make(n)):
            if p.digest in seen: continue
            seen.add(p.digest)
            qc=to_qiskit(p)
            expected=bool(oracle(qc,n))
            report=flow.verify(p)
            replay=flow.replay(p,report.evidence)
            verdict="PASS" if expected else "FAIL"
            if tuple(r.verdict for r in report.rows)!=(verdict,) or replay.status!="valid" or replay.verdicts!=(verdict,):
                raise RuntimeError("Differential mismatch "+p.digest)
            changed=not Statevector.from_instruction(qc).equiv(ideal)
            rows.append({"width":n,"kind":kind,"digest":p.digest,"verdict":verdict,
                         "changed_zero_input_state":changed})
    if not any(r["verdict"]=="FAIL" for r in rows): raise RuntimeError("No negative controls")
    return rows

def benchmark():
    # Both verify exactly the same one Pauli transition; the QContract
    # portable producer additionally creates/replays evidence internally.
    rng=random.Random(42)
    out=[]
    for n in (2,3,5,8,16,32,64):
        p=make(n); qc=to_qiskit(p); flow=plan(n)
        report=flow.verify(p).require(portable=True)
        tasks={"qiskit_pauli":lambda:oracle(qc,n),
               "qcontract_verify_portable":lambda:flow.verify(p),
               "qcontract_independent_replay":lambda:flow.replay(p,report.evidence),
               "export_qiskit":lambda:to_qiskit(p)}
        samples={k:[] for k in tasks}
        for f in tasks.values():
            for _ in range(5): f()
        for _ in range(51):
            keys=list(tasks);rng.shuffle(keys)
            for k in keys:
                start=time.perf_counter_ns();tasks[k]();samples[k].append(time.perf_counter_ns()-start)
        out.append({"width":n,"samples_ns":samples,"median_ns":{k:statistics.median(v) for k,v in samples.items()},
                    "evidence_bytes":len(report.evidence)})
    return out

if __name__=="__main__":
    rows=evaluate()
    summary={"cases":len(rows),"pass":sum(r["verdict"]=="PASS" for r in rows),
             "fail":sum(r["verdict"]=="FAIL" for r in rows),
             "changed_state_not_detected_by_single_claim":sum(r["changed_zero_input_state"] and r["verdict"]=="PASS" for r in rows)}
    Path("qpu-defect-performance.json").write_text(json.dumps({"summary":summary,"rows":rows,
        "timings":benchmark(),"environment":{"python":platform.python_version(),"platform":platform.platform(),"processor":platform.processor()}},indent=2))
    print(json.dumps(summary))

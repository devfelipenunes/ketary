"""Evaluate complete ideal-state stabilizer specifications, not hardware noise."""
import json
from pathlib import Path
from qcontract import ContractIR
from qcontract.models import ProgramIR, Operation
from qcontract.sdk_workflow import bind
from qcontract.qiskit_adapter import to_qiskit
from qiskit.quantum_info import Statevector
from qualify_defects import make, variants, plan

def label(n, wires, axis):
    chars=["I"]*n
    for w in wires:
        chars[n-1-w]=axis
    return "".join(chars)

def check(flow,p):
    report=flow.verify(p)
    replay=flow.replay(p,report.evidence)
    verdicts=tuple(r.verdict for r in report.rows)
    if replay.status!="valid" or replay.verdicts!=verdicts or not all(v in ("PASS","FAIL") for v in verdicts):
        raise RuntimeError("Unqualified replay")
    return all(v=="PASS" for v in verdicts)

def ghz():
    rows=[]
    for n in (2,3,5,8):
        flow=bind(ContractIR.states(n,x_parity="X"*n,**{
            f"z_pair_{i}":label(n,(0,i),"Z") for i in range(1,n)}))
        ideal=Statevector.from_instruction(to_qiskit(make(n)))
        seen=set()
        for kind,p in variants(make(n)):
            if p.digest in seen: continue
            seen.add(p.digest)
            same=Statevector.from_instruction(to_qiskit(p)).equiv(ideal)
            partial=check(plan(n),p)
            complete=check(flow,p)
            if complete!=same:
                raise RuntimeError("Complete stabilizer specification disagrees with statevector")
            rows.append({"width":n,"kind":kind,"digest":p.digest,"ideal_same_state":bool(same),
                         "single_transition_pass":partial,"complete_state_pass":complete})
    return rows

def bv():
    """Bernstein–Vazirani, exhaustive small secrets, explicit output state."""
    rows=[]
    for n in (2,3,4,5):
        width=n+1
        for secret in range(1<<n):
            ops=[Operation("x",(n,)),Operation("h",(n,))]
            ops += [Operation("h",(i,)) for i in range(n)]
            ops += [Operation("cx",(i,n)) for i in range(n) if (secret>>i)&1]
            ops += [Operation("h",(i,)) for i in range(n)]
            p=ProgramIR(width,tuple(ops))
            claims={f"output_{i}":("-" if (secret>>i)&1 else "")+label(width,(i,),"Z") for i in range(n)}
            claims["ancilla_minus"]="-"+label(width,(n,),"X")
            flow=bind(ContractIR.states(width,**claims))
            if not check(flow,p): raise RuntimeError("BV valid contract rejected")
            probs=Statevector.from_instruction(to_qiskit(p)).probabilities(qargs=list(range(n)))
            if abs(float(probs[secret])-1)>1e-10: raise RuntimeError("BV independent output mismatch")
            for i in range(n):
                faulty=ProgramIR(width,p.operations+(Operation("x",(i,)),))
                if check(flow,faulty): raise RuntimeError("BV output mutation undetected")
                probs=Statevector.from_instruction(to_qiskit(faulty)).probabilities(qargs=list(range(n)))
                if abs(float(probs[secret^(1<<i)])-1)>1e-10: raise RuntimeError("BV mutation oracle mismatch")
            rows.append({"bits":n,"secret":secret,"detected_output_mutations":n})
    return rows

if __name__=="__main__":
    rows=ghz(); applications=bv()
    summary={"ghz_cases":len(rows),"ghz_changed_states":sum(not r["ideal_same_state"] for r in rows),
             "ghz_single_claim_misses":sum(not r["ideal_same_state"] and r["single_transition_pass"] for r in rows),
             "ghz_complete_claim_misses":sum(not r["ideal_same_state"] and r["complete_state_pass"] for r in rows),
             "bv_secrets":len(applications),"bv_detected_output_mutations":sum(r["detected_output_mutations"] for r in applications),
             "physical_jobs":0}
    Path("qpu-state-contracts.json").write_text(json.dumps({"summary":summary,"ghz":rows,"bv":applications},indent=2))
    print(json.dumps(summary))

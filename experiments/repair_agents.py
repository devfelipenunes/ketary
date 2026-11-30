"""Deterministic tool-using repair agents, NOT independent LLM/human trials.

Same candidate space, randomized order, tool-call budget and hidden oracle.
Agent can only see its verifier's result, not the intended implementation.
Measure repair outcome and false acceptance, not human productivity.
"""
import json,random,time,statistics,runpy
from collections import Counter
from pathlib import Path
import numpy as np
from qiskit.quantum_info import Operator
from qcontract_v0_preview import verify
from qcontract_v0_preview.portable_report import make_report,check_report
m=runpy.run_path(str(Path(__file__).with_name("matched_workflow.py")))
fixtures=m["fixtures"];ours=m["ours"];sdk=m["qiskit_circuit"];plan_for=m["plan_for"];dense_props=m["dense_props"]

def oracle(task,n,ops,ref):
    u=Operator(sdk(n,ops)).data
    a,b=(u[:,0],ref[:,0]) if task=="GHZ" else (u,ref)
    phase=np.vdot(b,a)/np.vdot(b,b)
    return bool(abs(abs(phase)-1)<1e-10 and np.allclose(a,phase*b,rtol=0,atol=1e-10))

def edits(n,ops,seed):
    # All arms receive identical legal single edits. No oracle-dependent ordering.
    candidates=set()
    ops=tuple(ops)
    alphabet=[(g,i) for g in ("h","x","z","s","sdg","t") for i in range(n)]
    alphabet += [("cx",i,j) for i in range(n) for j in range(n) if i!=j]
    for i in range(len(ops)):
        candidates.add(ops[:i]+ops[i+1:])
        for g in alphabet:
            candidates.add(ops[:i]+(g,)+ops[i+1:])
    for i in range(len(ops)+1):
        for g in alphabet:candidates.add(ops[:i]+(g,)+ops[i:])
    candidates.discard(ops)
    result=sorted(candidates);random.Random(seed).shuffle(result)
    return [ops]+result

def run_agent(task,n,specs,reference,plan,candidates,arm,budget):
    calls=0;history=[];winner=None
    start=time.perf_counter_ns()
    for g in candidates[:budget]:
        calls+=1
        if arm=="basis":
            u=Operator(sdk(n,g)).data
            a,b=(u[:,0],reference[:,0]) if task=="GHZ" else (u,reference)
            status=["PASS" if np.allclose(abs(a)**2,abs(b)**2,rtol=0,atol=1e-10) else "FAIL"]
        elif arm=="matched":
            status=dense_props(Operator(sdk(n,g)).data,specs)
        else:
            p=ours(n,g);status=[r.status for r in verify(p,plan)]
        history.append({"candidate":[list(x) for x in g],"verdicts":status})
        if all(s=="PASS" for s in status):
            winner=g;break
    elapsed=(time.perf_counter_ns()-start)/1e6
    correct=winner is not None and oracle(task,n,winner,reference)
    replay=None
    if winner is not None and arm=="contract":
        p=ours(n,winner)
        replay=check_report(p,plan,make_report(p,plan)).status
        assert replay=="valid"
    return {"arm":arm,"calls":calls,"accepted":winner is not None,"correct":correct,
            "false_accept":winner is not None and not correct,"elapsed_ms":elapsed,
            "replay":replay,"history":history}

def main():
    blocks=[];budget=96
    for task,n,specs,g,variants in fixtures():
        ref=Operator(sdk(n,g)).data;plan=plan_for(n,specs)
        # Include original, equivalent variants, and every authored defect.
        for i,(name,ops,valid) in enumerate(variants):
            assert oracle(task,n,ops,ref)==valid
            # Two deterministic candidate orderings; all methods same order within a block.
            for seed in (17,71):
                candidates=edits(n,ops,seed+i)
                arms=["basis","matched","contract"];random.Random(seed+i).shuffle(arms)
                results=[run_agent(task,n,specs,ref,plan,candidates,a,budget) for a in arms]
                assert all(not r["false_accept"] for r in results if r["arm"]!="basis")
                if valid:assert all(r["correct"] and r["calls"]==1 for r in results)
                blocks.append({"task":task,"case":name,"seed":seed,"initially_valid":valid,
                               "candidate_count":len(candidates),"contract_digest":plan.digest,"results":results})
    summary={}
    for arm in ("basis","matched","contract"):
        rs=[r for b in blocks for r in b["results"] if r["arm"]==arm]
        faults=[r for b in blocks if not b["initially_valid"] for r in b["results"] if r["arm"]==arm]
        summary[arm]={"runs":len(rs),"defect_runs":len(faults),"correct":sum(r["correct"] for r in rs),
            "repaired_defects":sum(r["correct"] for r in faults),"false_accept":sum(r["false_accept"] for r in rs),
            "not_accepted":sum(not r["accepted"] for r in rs),"calls":sum(r["calls"] for r in rs),
            "median_calls":statistics.median(r["calls"] for r in faults),
            "median_ms":statistics.median(r["elapsed_ms"] for r in faults)}
    print(json.dumps({"scope":"actual deterministic autonomous search agents; not LLM trials, independent participants, or productivity measurement; authored fixtures and shared CI","budget":budget,"blocks":blocks,"summary":summary},indent=2))
if __name__=="__main__":main()

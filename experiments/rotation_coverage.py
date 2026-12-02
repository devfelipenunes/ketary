"""Measure bounded library coverage; no universal approximation guarantee."""
import json,math,random,statistics,sys,time,tracemalloc
from pathlib import Path
import numpy as np
from qiskit.circuit.library import RXGate,RYGate,RZGate
from qiskit.quantum_info import Operator
from qcontract.qiskit_adapter import to_qiskit
from qcontract.variational import RotationLibrary

def phase_norm(u,v):
    a=u/np.sqrt(np.linalg.det(u));b=v/np.sqrt(np.linalg.det(v))
    return float(min(np.linalg.norm(a-b,2),np.linalg.norm(a+b,2)))

def main():
    rng=random.Random(731)
    tasks=[(axis,k*math.pi/8,"nominal") for axis in "xyz" for k in range(16)]
    tasks += [(axis,rng.uniform(-math.pi,math.pi),"unseen") for axis in "xyz" for _ in range(12)]
    gates=dict(zip("xyz",(RXGate,RYGate,RZGate)))
    rows=[]
    for cap in (32768,65536,100000):
        start=time.perf_counter_ns();lib=RotationLibrary(max_depth=24,max_states=cap);prepare=time.perf_counter_ns()-start
        items=[]
        for axis,angle,kind in tasks:
            start=time.perf_counter_ns();r=lib.synthesize(axis,angle,tolerance=.1);elapsed=time.perf_counter_ns()-start
            measured=phase_norm(Operator(gates[axis](angle)).data,Operator(to_qiskit(r.program)).data)
            assert abs(measured-r.estimated_error)<1e-9
            short=lib.synthesize(axis,angle,tolerance=.1,strategy="shortest")
            measured_short=phase_norm(Operator(gates[axis](angle)).data,Operator(to_qiskit(short.program)).data)
            assert abs(measured_short-short.estimated_error)<1e-9
            assert short.within_tolerance==r.within_tolerance and len(short.program.operations)<=len(r.program.operations)
            items.append(dict(axis=axis,angle=angle,kind=kind,error=r.estimated_error,gates=len(r.program.operations),short_error=short.estimated_error,short_gates=len(short.program.operations),lookup_ns=elapsed))
        summaries=[]
        for kind in ("nominal","unseen"):
            group=[r for r in items if r["kind"]==kind]
            summaries.append(dict(kind=kind,count=len(group),coverage={str(t):sum(r["error"]<=t for r in group) for t in (.01,.025,.05,.1)},max_error=max(r["error"] for r in group),median_error=statistics.median(r["error"] for r in group),median_lookup_ns=statistics.median(r["lookup_ns"] for r in group),nearest_gates=sum(r["gates"] for r in group),shortest_gates=sum(r["short_gates"] for r in group)))
        rows.append(dict(cap=cap,states=lib.size,prepare_ns=prepare,summaries=summaries,items=items))
    for a,b in zip(rows,rows[1:]):
        assert all(y["error"]<=x["error"]+1e-12 for x,y in zip(a["items"],b["items"],strict=True))
    result=dict(schema="qcontract.rotation-coverage/v1",scope="bounded finite library, independent Qiskit operator check, 48 nominal and 36 seeded novel targets; not arbitrary angles or controlled rotations",rows=rows)
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps([dict(cap=r["cap"],states=r["states"],prepare_ns=r["prepare_ns"],summaries=r["summaries"]) for r in rows]))
if __name__=="__main__":main()

"""Benchpress 1.0-derived, bounded construction/manipulation pilot.

Upstream construction: random_clifford_circuit(100), seed 12345,
10*n*n gates, ten Clifford gate types (source blob 268b3f9702d2b8cf7425215b554f0d8f35c852a5).
Manipulation: CX Pauli twirl (source blob daff739f6914b476b32ad1c25c20d4db509599c5).
This is a scaled adapter experiment, NOT an official full Benchpress score.
"""
import importlib.metadata as md,json,sys,pathlib,time
import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.random import random_clifford_circuit
from qiskit.quantum_info import Clifford,Operator
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]))
from research.qcontract_v0.models import ProgramIR,Operation,MAX_GATES
from research.qcontract_v0.authoring_pilot import Circuit
from research.qcontract_v0.qiskit_adapter import to_qiskit

GATES=("cx","cz","cy","swap","x","y","z","s","sdg","h")
def lower(g,w):
    a=w[0]
    if g=="y":return [("sdg",(a,)),("x",(a,)),("s",(a,))]
    if g=="cz":return [("h",(w[1],)),("cx",w),("h",(w[1],))]
    if g=="cy":return [("sdg",(w[1],)),("cx",w),("s",(w[1],))]
    if g=="swap":return [("cx",w),("cx",w[::-1]),("cx",w)]
    if g not in GATES:raise ValueError(g)
    return [(g,w)]
def rows(q):
    return [(i.operation.name,tuple(q.find_bit(w).index for w in i.qubits)) for i in q.data]
def build(n,seq):
    c=Circuit(n)
    for g,w in seq:c.append(g,*w)
    return c.snapshot()
def twirl(p):
    # Single exact CX twirl from the source family's permitted Pauli pairs:
    # X on control before, X on both wires after.
    ops=[]
    for o in p.operations:
        if o.gate=="cx":
            a,b=o.wires
            ops.extend((Operation("x",(a,)),o,Operation("x",(a,)),Operation("x",(b,))))
        else:ops.append(o)
    return ProgramIR(p.width,tuple(ops))
def main():
    for g in GATES:
        n=2 if g in ("cx","cz","cy","swap") else 1
        q=QuantumCircuit(n);getattr(q,g)(*range(n))
        p=build(n,lower(g,tuple(range(n))))
        assert np.max(np.abs(Operator(q).data-Operator(to_qiskit(p)).data))<1e-12,g
    q=QuantumCircuit(2);q.cx(0,1)
    assert np.max(np.abs(Operator(q).data-Operator(to_qiskit(twirl(build(2,[("cx",(0,1))])))).data))<1e-12
    results=[]
    for n in (4,8,20,32,100):
        original=random_clifford_circuit(n,gates=list(GATES),num_gates=10*n*n,seed=12345)
        assert original.global_phase==0 and len(original.data)==10*n*n
        seq=[v for g,w in rows(original) for v in lower(g,w)]
        row={"width":n,"seed":12345,"original_gates":len(original.data),"lowered_gates":len(seq)}
        if len(seq)>MAX_GATES:
            results.append({**row,"status":"excluded","reason":"expanded gate cap"});continue
        start=time.perf_counter_ns();p=build(n,seq);ours=time.perf_counter_ns()-start
        start=time.perf_counter_ns();ref=QuantumCircuit(n)
        for g,w in seq:getattr(ref,g)(*w)
        ref_ns=time.perf_counter_ns()-start
        assert rows(ref)==[(o.gate,o.wires) for o in p.operations]
        assert Clifford(original)==Clifford(ref)
        start=time.perf_counter_ns();t=twirl(p);twirl_ns=time.perf_counter_ns()-start
        start=time.perf_counter_ns();other=QuantumCircuit(n)
        for g,w in seq:
            if g=="cx":other.x(w[0])
            getattr(other,g)(*w)
            if g=="cx":other.x(w[0]);other.x(w[1])
        other_ns=time.perf_counter_ns()-start
        assert rows(other)==[(o.gate,o.wires) for o in t.operations]
        assert Clifford(other)==Clifford(original)
        row.update(status="pass",twirled_gates=len(t.operations),source=p.digest,target=t.digest,
                   timings_ns={"construct_qcontract":ours,"construct_qiskit":ref_ns,"twirl_qcontract":twirl_ns,"twirl_qiskit":other_ns})
        results.append(row)
    print(json.dumps({"schema":"qcontract.benchpress-adapted/v1","versions":{"qiskit":md.version("qiskit"),"numpy":md.version("numpy")},
       "upstream":"Qiskit/benchpress 1.0, source blobs identified in module docstring",
       "scope":"scaled Clifford construction and restricted deterministic CX twirl; shared runner, no official score or speed ranking",
       "excluded_original_tests":["DTC build/twirl (arbitrary rotations)","QV build/import/basis translation","multi-control build/decompose","symbolic SU2 build/bind","bigint QASM2 import","random Clifford target basis rz/sx/x/cz"],
       "rows":results},indent=2))
    assert sum(r["status"]=="pass" for r in results)==4
if __name__=="__main__":main()

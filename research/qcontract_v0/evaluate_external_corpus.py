"""External MQT Bench corpus admission and matched numerical execution pilot.

Freeze requested cases, report every exclusion and do not transpile arbitrary
rotations into approximate Clifford+T. This is not a proof benchmark.
"""
import importlib.metadata as md
import json
import pathlib
import sys
import time
import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.library import HGate, SGate, SdgGate, XGate, ZGate, CXGate, TGate, TdgGate, CZGate, SwapGate
from qiskit.quantum_info import Statevector
from mqt.bench import BenchmarkLevel, get_benchmark

ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from research.qcontract_v0.models import ProgramIR,Operation
from research.qcontract_v0.reference_backend import run
from research.qcontract_v0.sparse_backend import run_sparse,ResourceLimit

FAMILIES=("ghz","graphstate","dj","bv","qft")
SIZES=(3,4,5,6,7,8)
SEED=20261129
GATE_TYPES={t:cls for cls in (HGate,SGate,SdgGate,XGate,ZGate,CXGate,TGate,TdgGate,CZGate,SwapGate)
            for t in (cls,type(cls()))}
class Excluded(ValueError):pass

def admit(qc):
    if type(qc) is not QuantumCircuit or qc.num_parameters or qc.global_phase!=0:
        raise Excluded("source type/parameters/global phase")
    seen_measure=False
    ops=[]; measurements=barriers=0
    for inst in qc.data:
        gate=inst.operation
        if gate.name=="barrier":
            barriers+=1;continue
        if gate.name=="measure":
            seen_measure=True;measurements+=1;continue
        if seen_measure or inst.clbits:
            raise Excluded("nonterminal measurement/classical control")
        cls=GATE_TYPES.get(type(gate))
        if cls is None or gate.base_class is not cls or gate.params:
            raise Excluded("unsupported gate: "+gate.name)
        if gate.mutable and gate.definition!=cls().definition:
            raise Excluded("modified gate definition")
        w=tuple(qc.find_bit(b).index for b in inst.qubits)
        if gate.name=="cz":
            a,b=w
            ops.extend((Operation("h",(b,)),Operation("cx",(a,b)),Operation("h",(b,))))
        elif gate.name=="swap":
            a,b=w
            ops.extend((Operation("cx",(a,b)),Operation("cx",(b,a)),Operation("cx",(a,b))))
        else:
            ops.append(Operation(gate.name,w))
    return ProgramIR(qc.num_qubits,tuple(ops)),measurements,barriers

def main():
    rows=[]
    for family in FAMILIES:
        for size in SIZES:
            row={"family":family,"requested_width":size,"seed":SEED}
            try:
                qc=get_benchmark(benchmark=family,level=BenchmarkLevel.ALG,circuit_size=size,seed=SEED)
            except Exception as exc:
                row.update(status="generation-error",reason=f"{type(exc).__name__}: {exc}")
                rows.append(row);continue
            row.update(source_width=qc.num_qubits,source_ops=dict(qc.count_ops()))
            try:
                p,m,b=admit(qc)
            except Excluded as exc:
                row.update(status="excluded",reason=str(exc));rows.append(row);continue
            # Compare only the ideal unitary prefix. Rebuild independently
            # from the source's original gates, ignoring verified terminal
            # measurement/barrier instructions (no dynamic operations).
            native=QuantumCircuit(qc.num_qubits)
            for inst in qc.data:
                if inst.operation.name not in ("measure","barrier"):
                    native.append(inst.operation,[qc.find_bit(w).index for w in inst.qubits])
            expected=Statevector.from_instruction(native).data
            start=time.perf_counter_ns();dense=run(p);dense_ns=time.perf_counter_ns()-start
            error=float(np.max(np.abs(np.asarray(dense.amplitudes)-expected)))
            start=time.perf_counter_ns()
            try:
                sparse=run_sparse(p)
                sparse_ns=time.perf_counter_ns()-start
                state=np.zeros(1<<p.width,dtype=complex)
                for i,a in sparse.amplitudes:state[i]=a
                sparse_error=float(np.max(np.abs(state-expected)))
                row.update(sparse_ns=sparse_ns,sparse_error=sparse_error,sparse_status="pass" if sparse_error<=1e-10 else "mismatch")
            except ResourceLimit as exc:
                row.update(sparse_status="exhausted",sparse_reason=str(exc))
            row.update(status="pass" if error<=1e-10 and row["sparse_status"]!="mismatch" else "mismatch",
                       program_digest=p.digest,terminal_measurements_removed=m,barriers_removed=b,
                       dense_error=error,dense_ns=dense_ns)
            rows.append(row)
    report={"scope":"matched numerical ideal prefix, not proof or speed ranking",
            "versions":{x:md.version(x) for x in ("mqt.bench","qiskit","numpy")},
            "requested":len(FAMILIES)*len(SIZES),"rows":rows}
    print(json.dumps(report,indent=2))
    if any(r["status"]=="mismatch" for r in rows) or not any(r["status"]=="pass" for r in rows):
        raise SystemExit(1)

if __name__=="__main__":main()

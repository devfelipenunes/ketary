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
from qiskit.circuit.library import HGate, SGate, SdgGate, XGate, ZGate, CXGate, TGate, TdgGate, CZGate, SwapGate, CCXGate
from qiskit.quantum_info import Statevector, Operator
from mqt.bench import BenchmarkLevel, get_benchmark

ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from research.qcontract_v0.models import ProgramIR,Operation
from research.qcontract_v0.reference_backend import run
from research.qcontract_v0.sparse_backend import run_sparse,ResourceLimit

FAMILIES=("ghz","graphstate","dj","bv","qft")
SIZES=(3,4,5,6,7,8)
SEED=20261129
GATE_TYPES={t:cls for cls in (HGate,SGate,SdgGate,XGate,ZGate,CXGate,TGate,TdgGate,CZGate,SwapGate,CCXGate)
            for t in (cls,type(cls()))}
class Excluded(ValueError):pass

def admit(qc):
    """Trusted generated benchmark circuits only, not a production importer."""
    from qiskit.circuit import Gate, Instruction
    if type(qc) is not QuantumCircuit or qc.num_parameters or qc.global_phase!=0:
        raise Excluded("source type/parameters/global phase")
    seen_measure=False
    ops=[]; measurements=barriers=0
    expansions=[]
    visits=0

    def emit(gate,w,depth,active):
        nonlocal visits
        visits+=1
        if visits>100_000 or depth>8 or len(ops)>100_000:
            raise Excluded("decomposition budget")
        if len(w)!=gate.num_qubits or len(set(w))!=len(w) or gate.num_clbits or gate.params:
            raise Excluded("gate signature")
        cls=GATE_TYPES.get(type(gate))
        if cls is not None and gate.base_class is cls:
            if gate.mutable and gate.definition!=cls().definition:
                raise Excluded("modified gate definition")
            if gate.name=="cz":
                a,b=w
                ops.extend((Operation("h",(b,)),Operation("cx",(a,b)),Operation("h",(b,))))
            elif gate.name=="swap":
                a,b=w
                ops.extend((Operation("cx",(a,b)),Operation("cx",(b,a)),Operation("cx",(a,b))))
            elif gate.name=="ccx":
                a,b,t=w
                seq=(("h",(t,)),("cx",(b,t)),("tdg",(t,)),("cx",(a,t)),
                     ("t",(t,)),("cx",(b,t)),("tdg",(t,)),("cx",(a,t)),
                     ("t",(b,)),("t",(t,)),("h",(t,)),("cx",(a,b)),
                     ("t",(a,)),("tdg",(b,)),("cx",(a,b)))
                ops.extend(Operation(g,ws) for g,ws in seq)
                expansions.append({"gate":"ccx","width":3,"children":{"h":2,"cx":6,"t":4,"tdg":3}})
            else:
                ops.append(Operation(gate.name,w))
            return
        # Only generic Oracle definitions produced by the pinned benchmark.
        # Admit recursive canonical gate children; don't approximate angles.
        if type(gate) not in (Gate,Instruction) or gate.name.lower() not in ("oracle","maj","uma"):
            raise Excluded("unsupported gate: "+gate.name)
        if id(gate) in active:
            raise Excluded("cyclic definition")
        definition=gate.definition
        if (type(definition) is not QuantumCircuit or definition.num_qubits!=len(w)
                or definition.num_clbits or definition.num_parameters or definition.global_phase!=0):
            raise Excluded("inadmissible Oracle definition")
        expansions.append({"gate":gate.name,"width":len(w),"children":dict(definition.count_ops())})
        for child in definition.data:
            if child.clbits:
                raise Excluded("classical Oracle child")
            emit(child.operation,tuple(w[definition.find_bit(q).index] for q in child.qubits),
                 depth+1,active|{id(gate)})

    for inst in qc.data:
        gate=inst.operation
        if gate.name=="barrier":
            barriers+=1;continue
        if gate.name=="measure":
            seen_measure=True;measurements+=1;continue
        if seen_measure or inst.clbits:
            raise Excluded("nonterminal measurement/classical control")
        emit(gate,tuple(qc.find_bit(b).index for b in inst.qubits),0,set())
    return ProgramIR(qc.num_qubits,tuple(ops)),measurements,barriers,expansions

def main():
    rows=[]
    cases=[(family,size,{}) for family in FAMILIES for size in SIZES]
    cases.extend(("cdkm_ripple_carry_adder",size,{"kind":"fixed" if size%2 else "full"}) for size in SIZES)
    for family,size,options in cases:
        row={"family":family,"requested_width":size,"seed":SEED,"options":options}
        try:
            qc=get_benchmark(benchmark=family,level=BenchmarkLevel.ALG,circuit_size=size,seed=SEED,**options)
        except Exception as exc:
            row.update(status="generation-error",reason=f"{type(exc).__name__}: {exc}")
            rows.append(row);continue
        row.update(source_width=qc.num_qubits,source_ops=dict(qc.count_ops()))
        try:
            p,m,b,expansions=admit(qc)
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
        # For newly expanded definitions, compare all basis columns,
        # not only the zero-input result. This is a numerical oracle,
        # not formal proof of a custom gate's semantics.
        column_error=0.0
        columns=0
        if expansions:
            matrix=Operator(native).data
            for j in range(1<<p.width):
                prefix=ProgramIR(p.width,tuple(Operation("x",(k,)) for k in range(p.width) if j&(1<<k)))
                actual=np.asarray(run(prefix.then(p)).amplitudes)
                column_error=max(column_error,float(np.max(np.abs(actual-matrix[:,j]))))
                columns+=1
        row.update(status="pass" if max(error,column_error)<=1e-10 and row["sparse_status"]!="mismatch" else "mismatch",
                   strict_column_error=column_error if columns else None,strict_columns=columns,
                   program_digest=p.digest,terminal_measurements_removed=m,barriers_removed=b,
                   dense_error=error,dense_ns=dense_ns,definition_expansions=expansions)
        rows.append(row)
    report={"scope":"matched numerical ideal prefix, not proof or speed ranking",
            "versions":{x:md.version(x) for x in ("mqt.bench","qiskit","numpy")},
            "requested":len(cases),"rows":rows}
    print(json.dumps(report,indent=2))
    if any(r["status"]=="mismatch" for r in rows) or not any(r["status"]=="pass" for r in rows):
        raise SystemExit(1)

if __name__=="__main__":main()

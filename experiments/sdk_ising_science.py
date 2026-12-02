"""Ideal commuting Ising-chain quench using parity ancillas, exact angle grid.

State simulation and independent analytical phase oracle; verified conservation
properties are NOT a complete proof of the intended Hamiltonian.
"""
import json,sys,math,time
from pathlib import Path
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qcontract import Circuit,ContractIR,ExecutionPolicy,ProgramIR,Observable,transition
from qcontract.models import Operation
from qcontract.domains import NamedDomain,Equivalent,Reference
from qcontract.sdk_workflow import bind

def build(n,angle,*,wrong_phase=False,wrong_bit=False,reference=False):
    width=2*n-1;ops=[Operation("h",(i,)) for i in range(n)]
    for i in range(n-1):
        a=n+i;ops.extend((Operation("cx",(i,a)),Operation("cx",(i+1,a))))
    for i in range(n-1):
        g=("s" if reference else "t") if angle==2 else "t"
        count=1 if reference else angle
        if wrong_phase and i==0:g="sdg" if reference else "tdg"
        ops.extend(Operation(g,(n+i,)) for _ in range(count))
    for i in reversed(range(n-1)):
        a=n+i;ops.extend((Operation("cx",(i+1,a)),Operation("cx",(i,a))))
    if wrong_bit:ops.append(Operation("x",(0,)))
    return ProgramIR(width,tuple(ops))
def case(n,angle):
    p=build(n,angle);w=p.width
    def o(i,axis):return Observable(w,1<<i if axis=="X" else 0,1<<i if axis=="Z" else 0)
    claims=tuple(transition("data_z_"+str(i),before=o(i,"X"),after=o(i,"Z")) for i in range(n))+tuple(transition("ancilla_z_"+str(i),before=o(n+i,"Z"),after=o(n+i,"Z")) for i in range(n-1))
    refs={}
    if angle==2:
        ref=build(n,angle,reference=True);refs={ref.digest:ref}
        claims+=(NamedDomain("angle_equivalence",Equivalent(Reference(w,ref.digest))),)
    workflow=bind(ContractIR(w,claims),references=refs)
    start=time.perf_counter_ns()
    report,result,usage=workflow.run(p,execution_policy=ExecutionPolicy(backend="dense"))
    elapsed=time.perf_counter_ns()-start
    assert workflow.replay(p,report.evidence).established
    # Independent direct formula: exp(i*angle*pi/4 * number of disagreeing adjacent bits).
    ideal=np.zeros(1<<w,complex)
    for x in range(1<<n):
        walls=sum(((x>>i)^(x>>(i+1)))&1 for i in range(n-1))
        ideal[x]=np.exp(1j*angle*math.pi/4*walls)/math.sqrt(1<<n)
    q=QuantumCircuit(w)
    for op in p.operations:getattr(q,op.gate)(*op.wires)
    exact=np.asarray(Statevector.from_instruction(q).data)
    actual=np.asarray(result.amplitudes)
    delta=float(max(abs(actual-ideal)));qdelta=float(max(abs(exact-ideal)))
    assert delta<1e-9 and qdelta<1e-9
    # Physical observables: X magnetization, nearest-neighbor ZZ energy, ancilla leakage.
    mx=[]
    for i in range(n):
        expectation=float(sum((ideal[x^(1<<i)].conjugate()*ideal[x]).real for x in range(1<<n)))
        got=result.expectation(o(i,"X"));assert abs(got-expectation)<1e-9;mx.append(got)
    zz=[]
    for i in range(n-1):
        obs=Observable(w,0,(1<<i)|(1<<(i+1)));value=result.expectation(obs);assert abs(value)<1e-9;zz.append(value)
    leak=float(sum(abs(actual[1<<n:])**2));assert leak<1e-12
    bad=build(n,angle,wrong_bit=True);assert not workflow.verify(bad).accepted
    phase=build(n,angle,wrong_phase=True);phase_report=workflow.verify(phase)
    # Z conservation alone is blind to phase defects. At angle 2, exact
    # reference equivalence adds discrimination. The phase-sensitive oracle
    # detects the wrong sign for both angles.
    assert phase_report.accepted==(angle==1)
    badq=QuantumCircuit(w)
    for op in phase.operations:getattr(badq,op.gate)(*op.wires)
    badstate=np.asarray(Statevector.from_instruction(badq).data)
    fidelity=float(abs(np.vdot(ideal,badstate))**2);assert fidelity<1-1e-6
    return {"spins":n,"wires":w,"angle_pi_over_4":angle,"gates":len(p.operations),"claims":len(claims),"portable_bytes":len(report.evidence),"qcontract_analytic_max_error":delta,"qiskit_analytic_max_error":qdelta,"x_magnetization":sum(mx)/n,"zz_energy":sum(zz),"ancilla_leakage":leak,"bit_mutant_rejected":True,"phase_mutant_accepted":phase_report.accepted,"phase_mutant_fidelity":fidelity,"verify_execute_ns":elapsed}
def main():
    rows=[case(n,a) for n in (3,4,5,6) for a in (1,2)]
    summary={"cases":len(rows),"max_wires":max(r["wires"] for r in rows),"claims":sum(r["claims"] for r in rows),"max_error":max(r["qcontract_analytic_max_error"] for r in rows),"qiskit_max_error":max(r["qiskit_analytic_max_error"] for r in rows),"bit_mutants_rejected":sum(r["bit_mutant_rejected"] for r in rows),"phase_mutants_detected":sum(not r["phase_mutant_accepted"] for r in rows),"phase_mutants_missed_by_conservation":sum(r["phase_mutant_accepted"] for r in rows)}
    Path(sys.argv[1]).write_text(json.dumps({"scope":"ideal commuting Ising-chain dynamics, discrete angles, complete analytical state oracle, not a general Hamiltonian solver or hardware result","summary":summary,"rows":rows},indent=2))
    print(json.dumps({"summary":summary}))
if __name__=="__main__":main()

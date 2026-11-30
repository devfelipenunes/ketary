"""Modular reversible arithmetic, finite exact contracts vs dense truth-table oracle."""
import json, numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator,Statevector,Pauli
from qcontract_v0_preview import Circuit,Observable,ContractIR,state_eigen,verify
from qcontract_v0_preview.domains import NamedDomain,Equivalent,Reference

def toffoli(c,a,b,t):
    c.h(t);c.cx(b,t);c.tdg(t);c.cx(a,t);c.t(t)
    c.cx(b,t);c.tdg(t);c.cx(a,t);c.t(b);c.t(t);c.h(t)
    c.cx(a,b);c.t(a);c.tdg(b);c.cx(a,b)
    return c

def sdk(p):
    q=QuantumCircuit(p.width)
    for o in p.operations:getattr(q,o.gate)(*o.wires)
    return q

def increment():
    c=Circuit(3);toffoli(c,0,1,2);return c.cx(0,1).x(0).snapshot()

def main():
    inc=increment();ref=inc.then(inc)
    ideal=np.zeros((8,8),complex)
    for k in range(8):ideal[(k+2)%8,k]=1
    assert np.allclose(Operator(sdk(ref)).data,ideal,rtol=0,atol=1e-10)
    # Direct independent +2 module: high bit toggles when bit1=1, then bit1 toggles.
    direct=Circuit(3).cx(1,2).x(1).snapshot()
    p=ContractIR(3,(NamedDomain("coherent +2",Equivalent(Reference(3,ref.digest),strict=True)),))
    rows=[]
    for name,g,want in (
        ("composed",ref,True),("direct",direct,True),
        ("refactored",direct.then(Circuit(3).h(0).h(0).snapshot()),True),
        ("phase_fault",direct.then(Circuit(3).z(0).snapshot()),False),
        ("carry_fault",Circuit(3).x(1).snapshot(),False)):
        numeric=bool(np.allclose(Operator(sdk(g)).data,ideal,rtol=0,atol=1e-10));assert numeric==want
        out=verify(g,p,engine="auto",references={ref.digest:ref})
        assert out[0].status==("PASS" if want else "FAIL")
        state_checks=[]
        for k in range(8):
            c=Circuit(3)
            for wire in range(3):
                if k>>wire&1:c.x(wire)
            prepared=c.snapshot().then(g)
            target=(k+2)%8
            plan=ContractIR(3,tuple(state_eigen(str(i),observable=Observable(3,0,1<<i,(target>>i)&1)) for i in range(3)))
            v=verify(prepared,plan,engine="auto")
            numeric_state=Statevector.from_instruction(sdk(prepared))
            expected=["PASS" if np.isclose(numeric_state.expectation_value(Pauli(("-" if target>>i&1 else "")+"I"*(2-i)+"Z"+"I"*i)),1,rtol=0,atol=1e-10) else "FAIL" for i in range(3)]
            assert [r.status for r in v]==expected
            state_checks.extend(expected)
        rows.append({"case":name,"expected":want,"exact_equivalence":out[0].status,"basis_claims":state_checks,"gates":len(g.operations)})
    assert all(v=="PASS" for v in rows[3]["basis_claims"]) # phase error invisible to populations
    print(json.dumps({"scope":"3-bit modular +2, ideal exact finite equivalence, no full scalable arithmetic library","rows":rows},indent=2))
if __name__=="__main__":main()

"""Installed Beta candidate interface tests, independent Qiskit oracle."""
import json, os
import importlib.metadata
from dataclasses import replace
from fractions import Fraction as F
from itertools import product
import numpy as np
from qiskit.quantum_info import Operator,Statevector
from qcontract import Circuit
from qcontract.clean_modules import Module,verify_clean,replay_clean
from qcontract.sdk_workflow import bind
from qcontract.models import ProgramIR,Operation
from qcontract.qiskit_adapter import to_qiskit
from qcontract.experimental_beta import (compose_clean,FinitePhaseFamily,certify_family,replay_family,certify_diagonal,replay_diagonal,compile_pipeline,replay_pipeline,ghz,fanout)

def reject(fn):
    try:fn()
    except (ValueError,TypeError):return
    raise AssertionError("invalid input admitted")

def main():
    version=importlib.metadata.version("qcontract-p02-core-local")
    assert version==os.environ.get("QCONTRACT_EXPECTED_BETA_VERSION","0.1.0a0+beta.1"),version
    counts={}
    m=Module(Circuit(3).cx(0,2).cx(2,1).cx(0,2).snapshot(),(2,))
    c=compose_clean(m,m)
    r=verify_clean(c);assert r.status=="PASS" and replay_clean(c,r)=="valid"
    assert np.allclose(Operator(to_qiskit(c.program)).data,np.eye(8),atol=1e-12,rtol=0)
    reject(lambda:compose_clean(m,Module(Circuit(3).x(2).snapshot(),(2,))))
    reject(lambda:compose_clean(m,Module(m.program,(1,))))
    counts["composition"]=3
    family_count=0
    for width in range(1,5):
        for wire in range(width):
            f=FinitePhaseFamily(width,wire,(0,2,4,6));e=certify_family(f)
            assert replay_family(f,e)
            assert not replay_family(f,replace(e,rows=e.rows[:-1]))
            assert not replay_family(f,replace(e,rows=e.rows[::-1]))
            for k in f.domain:
                expected=np.diag([np.exp(1j*np.pi*k/4) if i>>wire&1 else 1 for i in range(1<<width)])
                assert np.allclose(Operator(to_qiskit(f.program(k))).data,expected,atol=1e-12,rtol=0)
                family_count+=1
    reject(lambda:FinitePhaseFamily(1,0,(0,1)))
    counts["phase_bindings"]=family_count
    values=tuple(F(i,4) for i in range(-4,5));n=0
    for a,b,c,d in product(values,repeat=4):
        x,y=(a,b),(c,d);e=certify_diagonal(x,y);r=replay_diagonal(x,y,e)
        assert r is not None and r.lower==r.upper==max(abs(a-c),abs(b-d))
        assert replay_diagonal(x,y,replace(e,maximum=e.maximum+1)) is None;n+=1
    counts["diagonal_cases"]=n
    gates=[Operation(g,(w,)) for g in ("h","s","sdg","x","z","t","tdg") for w in (0,1)];n=0
    for a,b in product(gates,repeat=2):
        p=ProgramIR(2,(a,b,a,b));q,e=compile_pipeline(p)
        assert replay_pipeline(p,q,e)
        assert np.allclose(Operator(to_qiskit(p)).data,Operator(to_qiskit(q)).data,atol=1e-12,rtol=0)
        assert not replay_pipeline(p,q,replace(e,intermediate="0"*64));n+=1
    counts["compiler_cases"]=n
    for factory,stop in ((ghz,9),(fanout,6)):
        for n in range(2,stop):
            p,intent=factory(n);flow=bind(intent);r=flow.verify(p);r.require(portable=True)
            assert flow.replay(p,r.evidence).established
            assert not flow.replay(ProgramIR(n),r.evidence).established
            if factory is ghz:
                probs=Statevector.from_instruction(to_qiskit(p)).probabilities()
                assert abs(probs[0]-.5)<1e-12 and abs(probs[-1]-.5)<1e-12
            else:
                u=Operator(to_qiskit(p)).data
                for x in range(1<<n):
                    y=x^(((1<<n)-2) if x&1 else 0)
                    assert np.allclose(u[:,x],np.eye(1<<n)[:,y],atol=1e-12,rtol=0)
    counts["library_modules"]=11
    print(json.dumps({"distribution":version,"scope":"installed experimental local Beta overlay, not public or independent assurance","cases":counts}))
if __name__=="__main__":main()

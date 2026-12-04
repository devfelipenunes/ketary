"""Bounded product pilots: synthetic European call and learned parity classifier.

Uses installed independent core plus optional Qiskit reference; no real
market data, hardware, general amplitude estimation or quantum advantage.
"""
import json
import math
import platform
import time
from importlib.metadata import version

from qcontract import Circuit, ContractIR, ExecutionPolicy
from qcontract.sdk_workflow import bind
from qcontract.execution_policy import execute
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

POLICY = ExecutionPolicy(backend="dense")

def probabilities(program):
    start = time.perf_counter_ns()
    result, _ = execute(program, POLICY)
    p = [abs(x)**2 for x in result.amplitudes]
    return p, time.perf_counter_ns() - start

def oracle(width, gates):
    start = time.perf_counter_ns()
    circuit = QuantumCircuit(width)
    for gate, wires in gates:
        getattr(circuit, gate)(*wires)
    p = list(map(float, Statevector.from_instruction(circuit).probabilities()))
    return p, time.perf_counter_ns() - start

def close(a, b):
    assert len(a) == len(b)
    assert max(abs(x-y) for x,y in zip(a,b)) < 1e-10

def compare(program, gates):
    p, core_ns = probabilities(program)
    q, qiskit_ns = oracle(program.width, gates)
    close(p,q)
    assert abs(sum(p)-1) < 1e-10
    return p, {"core_execute_ns":core_ns, "qiskit_build_and_execute_ns":qiskit_ns}

def verify(program, intent, expected=True):
    flow = bind(intent)
    start = time.perf_counter_ns()
    report = flow.verify(program)
    elapsed = time.perf_counter_ns()-start
    replay = flow.replay(program, report.evidence)
    assert replay.status == "valid"
    assert report.accepted == expected and replay.established == expected
    if expected:
        report.require(portable=True)
    else:
        assert "FAIL" in replay.verdicts
        try:
            flow.run(program, execution_policy=POLICY)
        except ValueError:
            pass
        else:
            raise AssertionError("required failed contract authorized execution")
    return {"verdicts":list(replay.verdicts),"verify_ns":elapsed}

def finance():
    # Uniform four-state underlying S=(80,100,120,140), K=110.
    # q2 is a copied in-the-money flag from q1; pricing is classical
    # postprocessing of the simulated distribution, not amplitude estimation.
    intent=ContractIR.states(3, independent="IIX", coherence="XXI", correlated="ZZI")
    cases=[]
    for name, build, gates, accepted in (
        ("correct", Circuit(3).h(0).h(1).cx(1,2), [("h",(0,)),("h",(1,)),("cx",(1,2))], True),
        ("commuted", Circuit(3).h(1).cx(1,2).h(0), [("h",(1,)),("cx",(1,2)),("h",(0,))], True),
        ("phase_mutant", Circuit(3).h(0).h(1).cx(1,2).z(1), [("h",(0,)),("h",(1,)),("cx",(1,2)),("z",(1,))], False),
        ("missing_flag", Circuit(3).h(0).h(1), [("h",(0,)),("h",(1,))], False),
    ):
        p=build.snapshot()
        checked=verify(p,intent,accepted)
        probs,timings=compare(p,gates)
        for strike in (90,110,130):
            # Discount factor fixed to 1; only strike 110 has flag == ITM.
            price=sum(prob*max(80+20*(i&3)-strike,0) for i,prob in enumerate(probs))
            expected=sum(max(s-strike,0) for s in (80,100,120,140))/4
            assert abs(price-expected)<1e-10
        flag_error=sum(prob for i,prob in enumerate(probs) if ((i>>2)&1)!=((i>>1)&1))
        assert abs(flag_error-(0.5 if name=="missing_flag" else 0))<1e-10
        cases.append({"name":name,"accepted":accepted,"strike_110_price":sum(prob*max(80+20*(i&3)-110,0) for i,prob in enumerate(probs)),"flag_error":flag_error,**checked,**timings})
    return cases

def label(x):
    return ((x>>0)^(x>>2))&1

def feature(x, mask, phase=False):
    c=Circuit(5); gates=[]
    for i in range(4):
        if x>>i&1:
            c.x(i);gates.append(("x",(i,)))
    for i in range(4):
        if mask>>i&1:
            c.cx(i,4);gates.append(("cx",(i,4)))
    if phase:
        c.z(4);gates.append(("z",(4,)))
    return c.snapshot(),gates

def prediction(x,mask):
    p,gates=feature(x,mask)
    probs,timings=compare(p,gates)
    one=sum(prob for i,prob in enumerate(probs) if i>>4&1)
    assert min(abs(one),abs(one-1))<1e-10
    return int(one>0.5),timings

def classifier():
    # Frozen train/test split; grid search over fifteen nonempty parity masks.
    # Classical target x0 XOR x2; train search never accesses held-out labels.
    train=(0,1,2,4,8,3,5,10)
    test=tuple(x for x in range(16) if x not in train)
    candidates=[]
    for mask in range(1,16):
        score=sum(prediction(x,mask)[0]==label(x) for x in train)
        candidates.append((score,mask))
    score,mask=max(candidates,key=lambda row:(row[0],-row[1]))
    assert mask==5 and score==len(train)
    test_predictions=[prediction(x,mask)[0] for x in test]
    assert test_predictions==[label(x) for x in test]
    baseline=max(sum(label(x)==v for x in train) for v in (0,1))/len(train)
    majority=int(sum(label(x) for x in train)>len(train)/2)
    # All-input logical target mapping and X-target preservation for coherent
    # parity circuit; negative controls hold the intent fixed.
    intent=ContractIR.transitions(5, parity=("ZIZIZ","ZIIII"), target_x=("XIIII","XIIII"))
    good=Circuit(5).cx(0,4).cx(2,4).snapshot()
    rewrite=Circuit(5).cx(2,4).cx(0,4).snapshot()
    wrong=Circuit(5).cx(0,4).cx(1,4).snapshot()
    phase=Circuit(5).cx(0,4).cx(2,4).z(4).snapshot()
    checks=[{"name":name,**verify(p,intent,ok)} for name,p,ok in
            (("correct",good,True),("commuted",rewrite,True),("wrong_feature",wrong,False),("phase_mutant",phase,False))]
    # Actual classifier inference circuit: exact target property per input.
    for x in range(16):
        p,gates=feature(x,mask)
        intent_x=ContractIR.states(5, output=("-" if label(x) else "")+"ZIIII")
        verify(p,intent_x)
        faulty,fg=feature(x,mask,True)
        close(compare(p,gates)[0],compare(faulty,fg)[0])
    return {"selected_mask":mask,"train_size":len(train),"test_size":len(test),
            "train_accuracy":score/len(train),"test_accuracy":1.0,
            "train_majority_accuracy":baseline,
            "test_majority_accuracy":sum(label(x)==majority for x in test)/len(test),
            "candidate_scores":candidates,"all_input_controls":checks,
            "input_specific_contracts":16}

if __name__=="__main__":
    print(json.dumps({"scope":"ideal synthetic bounded applications; no physical execution, external usability evidence or speed ranking",
                      "python":platform.python_version(),"core":version("qcontract-p02-core-local"),
                      "qiskit":version("qiskit"),"finance":finance(),"classifier":classifier()},indent=2))

"""Deterministic negative controls on the installed SDK, not a security certification."""
import json
from unittest.mock import patch
import pytest
from qcontract import Circuit,ContractIR,ExecutionPolicy,transition
from qcontract.models import canonical,ProgramIR,Operation
from qcontract.domains import NamedDomain,Equivalent,Reference
from qcontract.sdk_workflow import bind,SDKPolicy
from qcontract.specialized_evidence import check_specialized
from qcontract.sparse_backend import ResourceLimit

def example(mode):
    if mode=="compact":
        p=Circuit(2).h(0).cx(0,1).snapshot()
        return p,bind(ContractIR.states(2,xx="XX",zz="ZZ"))
    p=Circuit(2).t(0).t(0).snapshot();ref=Circuit(2).s(0).snapshot()
    return p,bind(ContractIR(2,(transition("z",before="IZ",after="IZ"),NamedDomain("eq",Equivalent(Reference(2,ref.digest))))),references={ref.digest:ref})

@pytest.mark.parametrize("mode",["compact","specialized"])
def test_malformed_and_identity(mode):
    p,w=example(mode);r=w.verify(p).require(portable=True);raw=r.evidence
    obj=json.loads(raw)
    mutants=[b"",b"null",b"[]",b"\xff",raw+b" ",b'{"schema":1,"schema":2}',b'{"x":'+b'['*1100+b'0'+b']'*1100+b'}',b'{"x":NaN}',b"x"*8000001]
    for k in obj:
        for v in (None,True,[],{},-1,"unknown"):
            m=dict(obj);m[k]=v
            vraw=canonical(m)
            if vraw!=raw:mutants.append(vraw)
    for k in obj["rows"][0]:
        for v in (None,True,[],{},-1,"unknown"):
            m=json.loads(raw);m["rows"][0][k]=v
            vraw=canonical(m)
            if vraw!=raw:mutants.append(vraw)
    m=json.loads(raw);m["rows"].reverse();mutants.append(canonical(m))
    m=json.loads(raw);m["rows"].pop();mutants.append(canonical(m))
    for data in mutants:
        result=w.replay(p,data)
        assert not result.established,(mode,data[:200],result)
    assert w.replay(p,raw).established

def test_bad_work_preflight_no_replay():
    p,w=example("specialized");r=w.verify(p)
    for invalid in (True,-1,2000001,"4",[]):
        obj=json.loads(r.evidence);obj["rows"][-1]["work"]=invalid
        with patch("qcontract.specialized_evidence.replay_structured",side_effect=AssertionError("must preflight all work fields")):
            assert check_specialized(p,w.intent,canonical(obj),references=dict(w.references)).status=="invalid"

@pytest.mark.parametrize("kind",["refuted","budget","unsupported","numerical-limit"])
def test_no_execution_on_failed_policy(kind):
    p,w=example("compact");policy=ExecutionPolicy(backend="dense")
    if kind=="refuted":p=p.then(Circuit(2).z(0).snapshot())
    elif kind=="budget":w=bind(w.intent,policy=SDKPolicy(max_work=1))
    elif kind=="unsupported":
        p=Circuit(1).t(0).h(0).t(0).snapshot();w=bind(ContractIR.transitions(1,z=("Z","Z")))
    else:
        # Verification succeeds but the separate dense cap rejects.
        p=ProgramIR(13);w=bind(ContractIR.states(13,z="Z"+"I"*12))
        assert w.verify(p).accepted
        with pytest.raises(ResourceLimit,match="dense width cap"):w.run(p,execution_policy=policy)
        return
    with patch("qcontract.sdk_session.execute",side_effect=AssertionError("must never execute")):
        with pytest.raises(ValueError):w.run(p,execution_policy=policy)

def test_repeat_and_aggregate_budget():
    p=ProgramIR(2,(Operation("h",(0,)),)*200)
    plan=ContractIR(2,tuple(transition(str(i),before="IZ",after="IZ") for i in range(64)))
    w=bind(plan,policy=SDKPolicy(max_work=12800))
    a=w.verify(p);b=w.verify(p)
    assert a==b and a.accepted and sum(r.work for r in a.rows)==12800
    assert w.replay(p,a.evidence).established
    low=bind(plan,policy=SDKPolicy(max_work=12799))
    assert not low.verify(p).accepted and not low.replay(p,a.evidence).established

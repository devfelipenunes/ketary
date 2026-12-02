"""Compatibility snapshot from qualified R03 core wheel (SHA256 below).

These checks freeze only the explicitly documented candidate surface.
They are not a promise of compatibility for every internal module.
"""
import hashlib
import inspect
from qcontract import Circuit,ContractIR,transition
from qcontract.domains import NamedDomain,Equivalent,Reference
from qcontract.sdk_workflow import bind,SDKPolicy,BoundContract,replay_evidence
from qcontract.sdk_session import SDKSession,SDKReport

BASELINE_COMMIT="5ce2a3650e9e91ba676dfb85916167e861b3ada1"
BASELINE_CORE="71dda4cfddc6fe9938b23bf3bb718a91620b4379ec383fa4b7c707c2f0637aa0"

def test_signature_contract():
    signatures={
        bind:"(intent, *, policy=SDKPolicy(max_work=2000000, portable=True, interval=0), references=None)",
        replay_evidence:"(program, plan, raw, *, references=None, max_work=2000000)",
        SDKSession.verify:"(self, program, plan, *, max_work=2000000, portable=False, interval=0, references=None)",
        SDKSession.execute_verified:"(self, program, plan, *, execution_policy, portable=True, max_work=2000000, references=None, interval=0)",
        BoundContract.verify:"(self, program)",
        BoundContract.replay:"(self, program, raw)",
        BoundContract.run:"(self, program, *, execution_policy)",
        BoundContract.explain:"(self, program)",
        SDKReport.require:"(self, *, portable=False)",
    }
    for fn,want in signatures.items():assert str(inspect.signature(fn))==want,fn.__qualname__
    assert (SDKPolicy().max_work,SDKPolicy().portable,SDKPolicy().interval)==(2000000,True,0)

def test_compact_reference_bytes():
    p=Circuit(2).h(0).cx(0,1).snapshot()
    intent=ContractIR.states(2,xx="XX",zz="ZZ")
    old=b'{"contract":"6f5d009fcd53904a5fc74a95b40088bc75c3aa506cdcd6cc2ca03153434d8791","interval":0,"program":"1a4d757dd7180759b859bd0b85c8838a96636c852f6f9b11dba73868c67b0f4b","rows":[{"name":"xx","points":[],"verdict":"PASS"},{"name":"zz","points":[],"verdict":"PASS"}],"schema":"qcontract.compact-clifford/v1"}'
    w=bind(intent)
    assert w.verify(p).evidence==old and w.replay(p,old).established
    assert hashlib.sha256(bind(intent,policy=SDKPolicy(interval=256)).verify(p).evidence).hexdigest()=="da930ee24216ded39ad507e5faa9d353c29931ed93f50c8f545a65898f867d3a"

def test_specialized_reference_bytes():
    p=Circuit(2).t(0).t(0).snapshot();ref=Circuit(2).s(0).snapshot()
    intent=ContractIR(2,(transition("z",before="IZ",after="IZ"),NamedDomain("eq",Equivalent(Reference(2,ref.digest)))))
    old=b'{"contract":"0d5857c2799689821e0c90fdbac22ec110dde2f7c2c0a7538a415affe93230dd","max_work":2000000,"program":"3972f52b014dbcf7b096f6be53278dee011d1def1605150fd0826cb42e654a59","references":["aaf81de7724361b29f1d73071697185c712a533af5b6d17a365f62f83e168a11"],"rows":[{"name":"z","route":"structured-t","verdict":"PASS","work":10},{"name":"eq","route":"residual-diagonal","verdict":"PASS","work":6}],"schema":"qcontract.specialized-report/v1"}'
    w=bind(intent,references={ref.digest:ref})
    assert w.verify(p).evidence==old and w.replay(p,old).established
    assert not bind(intent,references={ref.digest:ref},policy=SDKPolicy(max_work=1)).replay(p,old).established

"""Internal trust-boundary audit; no independent reviewer or legal clearance claim."""
import json, pathlib, importlib.metadata
from qcontract import Circuit,ContractIR,transition
from qcontract.sdk_workflow import bind
from qcontract.experimental_binary import produce_binary,replay_binary
ROOT=pathlib.Path(__file__).resolve().parents[2]
def main():
    p=Circuit(2).h(0).cx(0,1).snapshot()
    c=transition("bell",before="IZ",after="XX")
    f=bind(ContractIR(2,(c,)));r=f.verify(p);r.require(portable=True)
    assert f.replay(p,r.evidence).established
    raw=produce_binary(p,c)
    assert replay_binary(p,c,raw).verdict=="PASS"
    controls=0
    for i in range(len(raw)):
        for bit in range(8):
            m=raw[:i]+bytes([raw[i]^(1<<bit)])+raw[i+1:]
            assert replay_binary(p,c,m).status=="invalid";controls+=1
    assert not f.replay(Circuit.from_program(p).z(0).snapshot(),r.evidence).established
    meta=importlib.metadata.metadata("qcontract-p02-core-local")
    mandatory=[x for x in meta.get_all("Requires-Dist",[]) if "extra ==" not in x]
    assert not mandatory
    inventory={name:(ROOT/name).is_file() for name in ("LICENSE","NOTICE","CONTRIBUTING.md","SECURITY.md","CODE_OF_CONDUCT.md","docs/qcontract/v0-acceptance-ledger.md","docs/qcontract/v0-pilot-and-rc-gates.md")}
    print(json.dumps({"scope":"internal checker mutation and file inventory only; no independent audit, legal or external approval","mutations":controls,"mandatory_dependencies":mandatory,"governance_inventory":inventory}))
if __name__=="__main__":main()

"""O04 exact envelope capacity and fail-fast preflight."""
from unittest.mock import patch
import json
from qcontract import ProgramIR,ContractIR,transition
from qcontract.models import Operation,canonical
from qcontract.compact_evidence import produce_compact,check_compact
from qcontract.wide_clifford import step

def fixture():
    p=ProgramIR(4,(Operation("h",(0,)),)*514)
    plan=ContractIR(4,(transition("z",before="IIIZ",after="IIIZ"),transition("negative é",before="-IIIX",after="IIIX")))
    return p,plan

def test_exact_canonical_cap_and_early_stop():
    p,plan=fixture();raw=produce_compact(p,plan,interval=256)
    with patch("qcontract.compact_evidence.MAX_BYTES",len(raw)):
        assert produce_compact(p,plan,interval=256)==raw
        assert check_compact(p,plan,raw).status=="valid"
    with patch("qcontract.compact_evidence.MAX_BYTES",len(raw)-1):
        assert produce_compact(p,plan,interval=256) is None
        assert check_compact(p,plan,raw).status=="invalid"
    with patch("qcontract.compact_evidence.MAX_BYTES",1),patch("qcontract.compact_evidence.step",side_effect=AssertionError("must reserve metadata first")):
        assert produce_compact(p,plan,interval=256) is None
    obj=json.loads(raw)
    for row in obj["rows"]:row["points"]=[]
    with patch("qcontract.compact_evidence.MAX_BYTES",len(canonical(obj))),patch("qcontract.compact_evidence.step",wraps=step) as calls:
        assert produce_compact(p,plan,interval=256) is None
        assert calls.call_count==256

def test_late_malformed_checkpoint_rejected_before_replay():
    p,plan=fixture();raw=produce_compact(p,plan,interval=256)
    for idx,value in ((0,513),(1,True),(1,16),(2,-1),(3,2)):
        obj=json.loads(raw);obj["rows"][-1]["points"][-1][idx]=value
        with patch("qcontract.compact_evidence.independent_step",side_effect=AssertionError("preflight must reject before replay")):
            assert check_compact(p,plan,canonical(obj)).status=="invalid"
    # A shape-valid but semantically wrong point still needs independent replay.
    obj=json.loads(raw);obj["rows"][-1]["points"][-1][3]^=1
    assert check_compact(p,plan,canonical(obj)).status=="invalid"
    assert check_compact(p,plan,raw).status=="valid"

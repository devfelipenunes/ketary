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


def test_reference_operation_cap_before_hashing():
    """Structural preparation must reject before expensive reference hashing."""
    from qcontract import Circuit
    from qcontract.domains import NamedDomain,Equivalent,Reference
    from qcontract.sdk_admission import admit_references
    p=Circuit(1).h(0).snapshot()
    r=ProgramIR(1,(Operation("x",(0,)),)*64)
    key=r.digest
    plan=ContractIR(1,(NamedDomain("eq",Equivalent(Reference(1,key))),))
    with patch.object(ProgramIR,"digest",property(lambda self: (_ for _ in ()).throw(AssertionError("must not hash before cap")))):
        try:
            admit_references(p,plan,{key:r},max_preparation_operations=64)
        except ValueError as e:
            assert "combined preparation operation cap" in str(e)
        else:
            raise AssertionError("preparation cap accepted")
    assert admit_references(p,plan,{key:r},max_preparation_operations=65).total_operations==65

def test_bounded_replay_process_diagnostic(record_property):
    """Trusted workload under OS limits; not hostile-code isolation or a dedicated benchmark."""
    import subprocess,sys
    import pytest
    if sys.platform!="linux":
        pytest.skip("Linux process CPU/address-space and RSS diagnostic")
    worker=r"""
import json,resource,time
resource.setrlimit(resource.RLIMIT_CPU,(15,15))
resource.setrlimit(resource.RLIMIT_AS,(256*1024*1024,256*1024*1024))
from qcontract import ProgramIR,ContractIR,transition
from qcontract.models import Operation
from qcontract.compact_evidence import produce_compact,check_compact
p=ProgramIR(4,(Operation("h",(0,)),)*514)
plan=ContractIR(4,tuple(transition(str(i),before="IIIZ",after="IIIZ") for i in range(64)))
cap=64*514
t=time.perf_counter()
raw=produce_compact(p,plan,interval=256,max_work=cap)
assert raw is not None
assert check_compact(p,plan,raw,max_work=cap).status=="valid"
assert check_compact(p,plan,raw,max_work=cap-1).status=="exhausted"
r=resource.getrusage(resource.RUSAGE_SELF)
print(json.dumps({"elapsed_seconds":time.perf_counter()-t,"cpu_seconds":r.ru_utime+r.ru_stime,"peak_rss_kib":r.ru_maxrss,"evidence_bytes":len(raw),"claims":64,"gates":514,"cpu_limit_seconds":15,"address_space_limit_mib":256,"wall_timeout_seconds":20}))
"""
    child=subprocess.run([sys.executable,"-I","-c",worker],capture_output=True,text=True,timeout=20,check=True)
    metrics=json.loads(child.stdout)
    assert metrics["claims"]==64 and metrics["gates"]==514
    assert metrics["peak_rss_kib"]>0 and metrics["evidence_bytes"]>0
    assert metrics["cpu_seconds"]>=0 and metrics["elapsed_seconds"]>=0
    record_property("bounded_replay_diagnostic",json.dumps(metrics,sort_keys=True))

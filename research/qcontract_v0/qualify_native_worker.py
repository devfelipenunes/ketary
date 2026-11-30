"""Qualification-only bounded native verifier subprocess using existing typed data.

No new public API. Linux limits are address space, CPU time and file size;
this does not enforce RSS or sandbox arbitrary Python/native code.
"""
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time

CAP=24*1024*1024
OUT_CAP=1024*1024
CPU=(20,21)
AS=1024**3

def require(ok,message):
    if not ok:raise ValueError(message)

def bounded_read(path,cap):
    with Path(path).open("rb") as f:raw=f.read(cap+1)
    require(len(raw)<=cap,"file cap")
    return raw

def limits():
    resource.setrlimit(resource.RLIMIT_AS,(AS,AS))
    resource.setrlimit(resource.RLIMIT_CPU,CPU)
    resource.setrlimit(resource.RLIMIT_FSIZE,(OUT_CAP,OUT_CAP))

def worker(path):
    from qcontract_v0_preview.models import ProgramIR,canonical,unique_object
    from qcontract_v0_preview.contracts import ContractIR
    from qcontract_v0_preview.bridge import preparation_inventory
    from qcontract_v0_preview.evidence_envelope import make_envelope
    require(resource.getrlimit(resource.RLIMIT_AS)==(AS,AS),"address space limit")
    require(resource.getrlimit(resource.RLIMIT_CPU)==CPU,"CPU limit")
    require(resource.getrlimit(resource.RLIMIT_FSIZE)==(OUT_CAP,OUT_CAP),"file limit")
    raw=bounded_read(path,CAP)
    data=json.loads(raw,object_pairs_hook=unique_object)
    require(type(data) is dict and set(data)=={"program","contract","references","max_work"} and canonical(data)==raw,"request")
    p=ProgramIR.from_json(canonical(data["program"]))
    plan=ContractIR.from_json(canonical(data["contract"]))
    require(type(data["references"]) is dict and len(data["references"])<=64,"references")
    refs={key:ProgramIR.from_json(canonical(value)) for key,value in data["references"].items()}
    require(all(key==value.digest for key,value in refs.items()),"reference identity")
    inv=preparation_inventory(p,plan,references=refs)
    evidence=make_envelope(p,plan,engine="native",references=refs,max_work=data["max_work"])
    require(len(evidence)<OUT_CAP,"evidence size")
    print(json.dumps({"inventory":inv,"envelope":json.loads(evidence)},separators=(",",":")))

def run_case(p,plan,refs,max_work,timeout=30):
    from qcontract_v0_preview.models import canonical
    from qcontract_v0_preview.evidence_envelope import check_envelope
    from qcontract_v0_preview.bridge import preparation_inventory
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1")
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        request=canonical({"program":p.to_data(),"contract":plan.to_data(),"references":{k:v.to_data() for k,v in refs.items()},"max_work":max_work})
        require(len(request)<=CAP,"request cap")
        inp=path/"request.json";inp.write_bytes(request)
        before=time.monotonic()
        with (path/"stdout").open("wb") as out,(path/"stderr").open("wb") as err:
            try:
                proc=subprocess.run([sys.executable,"-I",str(Path(__file__).resolve()),"--worker",str(inp)],
                    cwd=tmp,env=env,stdout=out,stderr=err,timeout=timeout,preexec_fn=limits)
            except subprocess.TimeoutExpired:
                return {"status":"timeout","rows":[]}
        elapsed=time.monotonic()-before
        if proc.returncode:
            return {"status":"worker-error","rows":[]}
        try:
            from qcontract_v0_preview.models import unique_object
            result=json.loads(bounded_read(path/"stdout",OUT_CAP),object_pairs_hook=unique_object)
            require(set(result)=={"inventory","envelope"},"response")
            require(result["inventory"]==preparation_inventory(p,plan,references=refs),"inventory identity")
            envelope=result["envelope"]
            require(envelope["summary"]["requested_query_budget"]==max_work and envelope["summary"]["requested_engine"]=="native","policy identity")
            checked=check_envelope(p,plan,canonical(envelope))
            require(checked["status"]=="partial" and all(row["checked_verdict"] is None for row in checked["rows"]),"native result is not independent proof")
        except (ValueError,TypeError,KeyError,RecursionError):
            return {"status":"worker-error","rows":[]}
        return {"status":"completed","rows":[r["claimed_status"] for r in checked["rows"]],
                "wall_seconds":elapsed,"inventory":result["inventory"]}

def main():
    from qcontract_v0_preview.models import ProgramIR,Operation,Observable
    from qcontract_v0_preview.contracts import Claim,ContractIR
    from qcontract_v0_preview.domains import NamedDomain,Equivalent,Reference
    assert sys.platform=="linux" and sys.flags.isolated
    z=Observable.from_label("IZ")
    p=ProgramIR(2,(Operation("h",(0,)),Operation("h",(0,))))
    ref=ProgramIR(2)
    plan=ContractIR(2,(Claim("transition","transition",z,z),
                       NamedDomain("reference",Equivalent(Reference(2,ref.digest),True))))
    good=run_case(p,plan,{ref.digest:ref},2_000_000)
    assert good["status"]=="completed" and good["rows"]==["PASS","PASS"],good
    bad=run_case(p,plan,{ref.digest:p},2_000_000)
    assert bad=={"status":"worker-error","rows":[]},bad
    zero=run_case(p,plan,{ref.digest:ref},1)
    assert zero["rows"]==["INCONCLUSIVE","INCONCLUSIVE"],zero
    assert run_case(p,plan,{ref.digest:ref},2_000_000,0.000001)=={"status":"timeout","rows":[]}
    wide=ProgramIR(64,(Operation("h",(0,)),)*100_000)
    o=Observable(64,0,1)
    batch=ContractIR(64,(Claim("one","transition",o,o),Claim("two","state-eigen",o)))
    large=run_case(wide,batch,{},1)
    assert large["status"]=="completed" and large["rows"]==["INCONCLUSIVE","INCONCLUSIVE"],large
    assert large["inventory"]["source_operations"]==100_000
    print(json.dumps({"status":"passed","valid_reference":good,"invalid_reference":bad,
        "zero_budget":zero,"maximum_gate_count":large,"timeout_control":"expired",
        "limits":{"address_space_mib":1024,"cpu_soft_seconds":20,"cpu_hard_seconds":21,"output_file_bytes":OUT_CAP,"wall_seconds":30},
        "scope":"Linux qualification-only typed worker, actual engine claims not independently replayed; no public runtime or hard RSS guarantee"}))

if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--worker":worker(sys.argv[2])
    else:main()

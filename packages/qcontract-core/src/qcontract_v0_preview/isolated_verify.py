"""Installed core-only verifier in a disposable subprocess.

Wall timeout on supported platforms; optional Linux address-space limit
(RLIMIT_AS, not RSS). Only fixed SDK worker code, not arbitrary Python.
This is not a sandbox, native profile, or guaranteed real-time scheduler.
"""
import json,math,pathlib,subprocess,sys,tempfile
from dataclasses import dataclass
from .models import ProgramIR, unique_object
from .engine_selection import select
from .contracts import ContractIR

@dataclass(frozen=True,slots=True)
class ProcessPolicy:
    timeout_seconds:float=10.0
    address_space_mib:int|None=None
    def __post_init__(self):
        if (type(self.timeout_seconds) not in (float,int) or
                not math.isfinite(self.timeout_seconds) or not 0<self.timeout_seconds<=120):
            raise ValueError("wall timeout")
        if self.address_space_mib is not None:
            if type(self.address_space_mib) is not int or not 64<=self.address_space_mib<=2048:
                raise ValueError("address space MiB")
            if sys.platform!="linux":raise ValueError("address-space limit supported on Linux only")

def verify_isolated(program,plan,*,policy=ProcessPolicy(),max_work=2_000_000):
    if type(program) is not ProgramIR or type(plan) is not ContractIR or program.width!=plan.width:
        raise ValueError("matching typed program and contract")
    if type(policy) is not ProcessPolicy or type(max_work) is not int or not 1<=max_work<=2_000_000:
        raise ValueError("typed policy and logical quota")
    identity={"program":program.digest,"contract":plan.digest}
    with tempfile.TemporaryDirectory() as td:
        p=pathlib.Path(td)/"program.json";c=pathlib.Path(td)/"contract.json"
        p.write_bytes(program.to_json());c.write_bytes(plan.to_json())
        args=[sys.executable,"-I","-m","qcontract_v0_preview.isolated_verify",
              str(p),str(c),str(max_work),str(policy.address_space_mib or 0)]
        try:
            result=subprocess.run(args,cwd=td,capture_output=True,timeout=policy.timeout_seconds,check=False)
        except subprocess.TimeoutExpired:
            return {**identity,"status":"timeout","rows":[]}
        if result.returncode!=0:
            return {**identity,"status":"worker-error","rows":[]}
        try:
            if len(result.stdout)>65536:raise ValueError("response cap")
            obj=json.loads(result.stdout,object_pairs_hook=unique_object)
            if type(obj) is not dict:raise ValueError("worker object")
            if obj=={"status":"resource-limit","rows":[]}:
                return {**identity,"status":"resource-limit","rows":[]}
            if set(obj)!={"status","program","contract","rows"} or obj.get("status")!="completed" or any(obj.get(k)!=v for k,v in identity.items()):
                raise ValueError("worker identity")
            rows=obj["rows"]
            if type(rows) is not list or len(rows)!=len(plan.claims):raise ValueError("worker rows")
            route=select(program,plan,engine="wide-clifford").engine
            quota=max_work//len(plan.claims)
            # The fixed core worker has exactly one route and known logical
            # gate-visit accounting. Reject malformed or inconsistent reports.
            for c,row in zip(plan.claims,rows):
                if type(row) is not dict or set(row)!={"name","status","route","work"}:
                    raise ValueError("worker row fields")
                if row["name"]!=c.name or row["route"]!=route or type(row["work"]) is not int:
                    raise ValueError("worker row identity")
                if route=="unsupported":
                    valid=row["status"]=="UNSUPPORTED" and row["work"]==0
                elif quota==0 or len(program.operations)>quota:
                    valid=row["status"]=="INCONCLUSIVE" and row["work"]==0
                else:
                    valid=row["status"] in ("PASS","FAIL") and row["work"]==len(program.operations)
                if not valid:raise ValueError("worker verdict or work")
            return {**identity,"status":"completed","rows":rows}
        except (ValueError,TypeError,KeyError,AttributeError,RecursionError):
            return {**identity,"status":"worker-error","rows":[]}

def worker():
    try:
        p,c,quota,limit=sys.argv[1:]
        if int(limit):
            import resource
            cap=int(limit)*1024*1024
            _,hard=resource.getrlimit(resource.RLIMIT_AS)
            cap=cap if hard==resource.RLIM_INFINITY else min(cap,hard)
            resource.setrlimit(resource.RLIMIT_AS,(cap,cap))
        from .preview import verify
        def read(path,cap):
            with pathlib.Path(path).open("rb") as f:raw=f.read(cap+1)
            if len(raw)>cap:raise ValueError("input cap")
            return raw
        program=ProgramIR.from_json(read(p,8_000_000))
        plan=ContractIR.from_json(read(c,12_000_000))
        rows=verify(program,plan,max_work=int(quota))
        print(json.dumps({"status":"completed","program":program.digest,"contract":plan.digest,
            "rows":[{"name":r.name,"status":r.status,"route":r.route,"work":r.logical_work} for r in rows]}))
    except MemoryError:
        print('{"status":"resource-limit","rows":[]}')
if __name__=="__main__":worker()

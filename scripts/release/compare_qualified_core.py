"""Paired same-host comparison of two exact previously qualified core wheels.

Shared Linux CI is controlled for Python, workload, affinity and order, not
a dedicated host. Report raw samples and descriptive statistics, never a
general speed ranking or a significance claim.
"""
import hashlib
import json
import os
from pathlib import Path
import platform
import runpy
import statistics
import subprocess
import sys
import tempfile
import venv

ROOT=Path(__file__).resolve().parents[2]
BASE="ac6874868c916034f30251107ba647ac102eb972"
CANDIDATE="7e5b0da326f58bc6021ce08355b37d559f74dfbc"
HASHES={BASE:"e10332d9928530ff41b8fffb95c2de94c764b17d8bd24de765f6cae0a1cb7cd9",
        CANDIDATE:"0250af8648b368e1e7a6343e369addad59909effaf8142d9061faf0b3ab6a4ab"}
WORKER=r"""
import hashlib,json,sys,time
from qcontract_v0_preview.models import ProgramIR,Operation,Observable
from qcontract_v0_preview.contracts import Claim,ContractIR
from qcontract_v0_preview import verify
n=int(sys.argv[1])
p=ProgramIR(16,tuple(Operation("h",(i%16,)) for i in range(1024)))
z=Observable(16,0,1)
plan=ContractIR(16,tuple(Claim(str(i),"transition",z,z) if i%2==0 else
                         Claim(str(i),"state-eigen",z) for i in range(n)))
for _ in range(2):verify(p,plan)
start=time.perf_counter_ns()
rows=verify(p,plan)
elapsed=time.perf_counter_ns()-start
assert len(rows)==n and all(r.status=="PASS" for r in rows)
print(json.dumps({"ns":elapsed,"report_sha256":hashlib.sha256(repr(rows).encode()).hexdigest()}))
"""

def install(root,bundle,commit):
    m,paths=runpy.run_path(str(ROOT/"research/qcontract_v0/install_bundle.py"))["checked_files"](bundle)
    assert m["commit"]==commit
    wheel,=(p for p in paths if p.name.startswith("qcontract_v0_preview_local-"))
    assert hashlib.sha256(wheel.read_bytes()).hexdigest()==HASHES[commit]
    venv.EnvBuilder(with_pip=True,system_site_packages=False).create(root)
    exe=root/"bin/python"
    subprocess.run([str(exe),"-I","-m","pip","install","--no-deps","--no-index",str(wheel)],
                   check=True,stdout=sys.stderr,timeout=60)
    return exe

def sample(exe,n):
    return json.loads(subprocess.check_output([str(exe),"-I","-c",WORKER,str(n)],timeout=30,text=True))

def describe(values):
    return {"median_ns":statistics.median(values),"p95_ns":statistics.quantiles(values,n=100,method="inclusive")[94],
            "minimum_ns":min(values),"maximum_ns":max(values)}

def main():
    assert sys.platform=="linux" and sys.version_info[:2]==(3,12)
    cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu})
    paths=[Path(x).resolve() for x in sys.argv[1:]]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        exes={commit:install(root/name,bundle,commit) for name,bundle,commit in
              zip(("baseline","candidate"),paths,(BASE,CANDIDATE))}
        results=[]
        for n in (1,16,64):
            pairs=[]
            for i in range(21):
                order=(BASE,CANDIDATE) if i%2==0 else (CANDIDATE,BASE)
                data={commit:sample(exes[commit],n) for commit in order}
                assert data[BASE]["report_sha256"]==data[CANDIDATE]["report_sha256"]
                pairs.append({"order":list(order),"samples":data})
            stats={commit:describe([p["samples"][commit]["ns"] for p in pairs]) for commit in (BASE,CANDIDATE)}
            results.append({"claims":n,"operations":1024,"pairs":pairs,"statistics":stats,
                "median_ratio":stats[BASE]["median_ns"]/stats[CANDIDATE]["median_ns"]})
        model=next((line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                    if line.startswith("model name")),None)
        print(json.dumps({"schema":"qcontract.paired-core-comparison/v1","baseline":BASE,
            "candidate":CANDIDATE,"wheel_hashes":HASHES,"python":sys.version,"platform":platform.platform(),
            "cpu_model":model,"affinity":[cpu],"warmup_per_process":2,"pairs_per_workload":21,
            "worker_sha256":hashlib.sha256(WORKER.encode()).hexdigest(),"workloads":results,
            "scope":"shared CI paired measurement; no dedicated-host or external replication claim"},indent=2))

if __name__=="__main__":main()

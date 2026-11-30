"""Measure the existing installed native qualification in an isolated child.

Linux-only RLIMIT_AS and CPU seconds, not RSS enforcement or a public sandbox.
Fixed SDK qualification script; no untrusted code or new public API.
"""
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
TARGET=ROOT/"research/qcontract_v0/qualify_native_preview.py"

def limits():
    resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3))
    resource.setrlimit(resource.RLIMIT_CPU,(20,21))

def main():
    assert sys.platform=="linux" and sys.flags.isolated
    cmd=[sys.executable,"-I",str(TARGET)]
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1")
    before=time.monotonic()
    result=subprocess.run(cmd,capture_output=True,timeout=30,env=env,preexec_fn=limits)
    elapsed=time.monotonic()-before
    if result.returncode:
        raise RuntimeError("bounded native qualification failed: "+result.stderr.decode(errors="replace")[-2000:])
    assert len(result.stdout)<=65536
    data=json.loads(result.stdout)
    assert data["families"]==10 and data["qiskit_installed"] is False
    assert all(r["status"]=="PASS" for r in data["identity"])
    assert data["zero_quota"]==10
    rss=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    try:
        subprocess.run(cmd,capture_output=True,timeout=0.000001,env=env)
    except subprocess.TimeoutExpired:
        pass
    else:
        raise AssertionError("timeout control did not expire")
    cases=json.loads(subprocess.check_output([sys.executable,"-I",str(TARGET.with_name("qualify_native_worker.py"))],text=True,env=env,timeout=120))
    assert cases["status"]=="passed"
    print(json.dumps({"typed_worker_cases":cases,"families":10,"status":"passed","wall_seconds":elapsed,
                      "peak_child_rss_kib":rss,"address_space_limit_mib":1024,
                      "cpu_soft_seconds":20,"cpu_hard_seconds":21,"wall_timeout_seconds":30,
                      "timeout_control":"expired","scope":"fixed installed native qualification workload on Linux; not a general native worker or hard RSS cap"}))

if __name__=="__main__":main()

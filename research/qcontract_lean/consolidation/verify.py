"""Experimental launcher; no QContract import. SHA256 is stdlib TCB."""
import argparse
import hashlib
import json
import os
import pathlib
import subprocess
import sys

ROOT=pathlib.Path(__file__).resolve().parents[1]
MAX_BYTES=8_000_000
def read_bounded(path):
    with open(path,"rb") as f:
        raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("input cap")
    return raw

def request(program,claim,certificate,budget=2_000_000):
    if type(budget) is not int or not 1<=budget<=2_000_000:
        raise ValueError("budget")
    if any(type(b) is not bytes or len(b)>MAX_BYTES for b in (program,claim,certificate)):
        raise ValueError("bounded bytes")
    return json.dumps({"program":program.decode("ascii"),"claim":claim.decode("ascii"),
        "certificate":certificate.decode("ascii"),"digest":hashlib.sha256(program).hexdigest(),
        "budget":budget},separators=(",",":"),ensure_ascii=True).encode("ascii")+b"\n"

def run_requests(rows):
    env={**os.environ,"LEAN_PATH":"."}
    p=subprocess.run(["lean","--run","VerifyCli.lean"],cwd=ROOT,env=env,input=b"".join(rows),
        capture_output=True,timeout=180,check=True)
    results=p.stdout.decode("ascii").splitlines()
    # lean --run prints #print axioms; only exact protocol records are results.
    results=[r for r in results if r in {"valid:PASS","valid:FAIL","invalid","exhausted"}]
    if len(results)!=len(rows):raise RuntimeError("protocol cardinality")
    return results

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("program");p.add_argument("claim");p.add_argument("certificate")
    p.add_argument("--budget",type=int,default=2_000_000)
    a=p.parse_args()
    try:
        row=request(*(read_bounded(v) for v in (a.program,a.claim,a.certificate)),budget=a.budget)
        print(run_requests([row])[0])
    except (ValueError,UnicodeError,OSError,subprocess.SubprocessError,RuntimeError) as e:
        print(f"verification unavailable: {e}",file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())

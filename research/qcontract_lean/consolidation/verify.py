"""Experimental launcher; no QContract import. SHA256 is stdlib TCB."""
import argparse
import hashlib
import json
import os
import pathlib
import subprocess
import selectors
import time
import tempfile
import sys

ROOT=pathlib.Path(__file__).resolve().parents[1]
MAX_BYTES=8_000_000
def read_bounded(path):
    with open(path,"rb") as f:
        raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("input cap")
    return raw

def request(program,claim,certificate,budget=2_000_000,*,framed=None):
    if type(budget) is not int or not 1<=budget<=2_000_000:
        raise ValueError("budget")
    if any(type(b) is not bytes or len(b)>MAX_BYTES for b in (program,claim,certificate)):
        raise ValueError("bounded bytes")
    if framed is None:framed=os.environ.get("QCONTRACT_LEAN_FRAMED")=="1"
    if framed:
        fields=(str(budget).encode("ascii"),hashlib.sha256(program).hexdigest().encode("ascii"),program,claim,certificate)
        if any(b"\n" in b or b"\r" in b for b in fields):raise ValueError("framed transport requires single-line ASCII fields")
        for b in fields:b.decode("ascii")
        return b"\n".join(fields)+b"\n"
    return json.dumps({"program":program.decode("ascii"),"claim":claim.decode("ascii"),
        "certificate":certificate.decode("ascii"),"digest":hashlib.sha256(program).hexdigest(),
        "budget":budget},separators=(",",":"),ensure_ascii=True).encode("ascii")+b"\n"

def command(framed=None,fast=None,adaptive=None):
    if adaptive is None:adaptive=os.environ.get("QCONTRACT_LEAN_ADAPTIVE")=="1"
    if fast is None:fast=os.environ.get("QCONTRACT_LEAN_FAST")=="1"
    if fast and adaptive:raise ValueError("select one reader mode")
    if (fast or adaptive) and framed is False:raise ValueError("fast requires framed mode")
    if framed is None:framed=os.environ.get("QCONTRACT_LEAN_FRAMED")=="1"
    binary=os.environ.get("QCONTRACT_LEAN_BINARY")
    if binary:
        path=pathlib.Path(binary).resolve(strict=True)
        if not path.is_file():raise ValueError("not an executable file")
        if (fast or adaptive) and not framed:raise ValueError("fast requires framed mode")
        return [str(path)]+(["--framed-adaptive" if adaptive else "--framed-fast" if fast else "--framed"] if framed else [])
    if framed:raise ValueError("framed transport requires native binary")
    return ["lean","--run","VerifyCli.lean"]

def run_requests(rows):
    env={**os.environ,"LEAN_PATH":"."}
    p=subprocess.run(command(),cwd=ROOT,env=env,input=b"".join(rows),
        capture_output=True,timeout=180,check=True)
    results=p.stdout.decode("ascii").splitlines()
    # lean --run prints #print axioms; only exact protocol records are results.
    results=[r for r in results if r in {"valid:PASS","valid:FAIL","invalid","exhausted"}]
    if len(results)!=len(rows):raise RuntimeError("protocol cardinality")
    return results

class Session:
    """Local persistent Lean subprocess. No untrusted raw protocol exposure."""
    def __init__(self,timeout=30,framed=None,fast=None,adaptive=None):
        self.adaptive=adaptive
        self.fast=fast
        self.framed=framed
        self.timeout=timeout
        self.proc=None
        self.stderr=None
        self.buffer=bytearray()
    def __enter__(self):
        self.stderr=tempfile.TemporaryFile()
        self.proc=subprocess.Popen(command(self.framed,self.fast,self.adaptive),cwd=ROOT,
            env={**os.environ,"LEAN_PATH":"."},stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            stderr=self.stderr,bufsize=0)
        return self
    def query(self,row):
        if self.proc is None or self.proc.poll() is not None:raise RuntimeError("session unavailable")
        deadline=time.monotonic()+self.timeout
        # Nonblocking pipe writes and reads, including large requests.
        # A timeout poisons the session; never reuse after a partial response.
        try:
            with selectors.DefaultSelector() as sel:
                fd=self.proc.stdin.fileno();os.set_blocking(fd,False)
                sel.register(fd,selectors.EVENT_WRITE)
                pending=memoryview(row)
                while pending:
                    if not sel.select(max(0,deadline-time.monotonic())):raise TimeoutError("write")
                    try:n=os.write(fd,pending)
                    except BlockingIOError:continue
                    if not n:raise RuntimeError("closed pipe")
                    pending=pending[n:]
                sel.unregister(fd)
                fd=self.proc.stdout.fileno();os.set_blocking(fd,False)
                sel.register(fd,selectors.EVENT_READ)
                while True:
                    while b"\n" in self.buffer:
                        i=self.buffer.index(10);line=bytes(self.buffer[:i]).decode("ascii")
                        del self.buffer[:i+1]
                        if line in {"valid:PASS","valid:FAIL","invalid","exhausted"}:return line
                    if len(self.buffer)>65536:raise RuntimeError("protocol line cap")
                    if not sel.select(max(0,deadline-time.monotonic())):raise TimeoutError("read")
                    try:chunk=os.read(fd,65536)
                    except BlockingIOError:continue
                    if not chunk:raise RuntimeError("Lean exited")
                    self.buffer.extend(chunk)
        except BaseException:
            self.proc.kill();self.proc.wait()
            raise
    def __exit__(self,*args):
        if self.proc is not None:
            if self.proc.stdin:self.proc.stdin.close()
            try:self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait()
            if self.proc.stdout:self.proc.stdout.close()
        if self.stderr:self.stderr.close()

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

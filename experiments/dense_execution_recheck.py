"""Unprofiled timings, exact output hashes and separate Python peak."""
import hashlib,json,random,statistics,sys,time,tracemalloc
from pathlib import Path
from qcontract import Circuit,ExecutionPolicy
from qcontract.execution_policy import execute
def main():
    rows=[]
    for n in (2,4,6,8,10,12):
        for seed in (17,31):
            rng=random.Random(seed);c=Circuit(n)
            for w in range(n):c.h(w)
            for _ in range(32):
                a,b=rng.sample(range(n),2);c.cx(a,b).t(a).h(b)
            p=c.snapshot();policy=ExecutionPolicy(backend="dense");r,u=execute(p,policy);samples=[]
            expected=hashlib.sha256(json.dumps([[x.real.hex(),x.imag.hex()] for x in r.amplitudes],separators=(",",":")).encode()).hexdigest()
            for _ in range(9):
                t=time.perf_counter_ns();r2,u2=execute(p,policy);samples.append(time.perf_counter_ns()-t);assert r2==r and u2==u
            tracemalloc.start();r3,u3=execute(p,policy);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();assert r3==r and u3==u
            rows.append(dict(width=n,seed=seed,program=p.digest,gates=len(p.operations),amplitudes=expected,work=u.work,support=u.peak_support,samples_ns=samples,python_peak_bytes=peak))
    Path(sys.argv[1]).write_text(json.dumps({"rows":rows},indent=2)+"\n")
if __name__=="__main__":main()

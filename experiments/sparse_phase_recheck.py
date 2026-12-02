"""Frozen-wheel comparison for sparse phase and mixed workloads."""
import hashlib,json,random,statistics,sys,time,tracemalloc
from pathlib import Path
from qcontract import Circuit,ExecutionPolicy
from qcontract.execution_policy import execute

def main():
    rows=[]
    for n in (4,8,12,16,32,64):
        for k in (1,min(n,8)):
            for mode in ("phase","mixed"):
                c=Circuit(n)
                for i in range(k):c.h(i)
                rng=random.Random(42+n+k)
                for j in range(96):
                    a=rng.randrange(n)
                    c.append(rng.choice(("s","sdg","z","t","tdg")),a)
                    if mode=="mixed" and j%4==0:
                        b=(a+1)%n;c.cx(a,b).x(b)
                p=c.snapshot();policy=ExecutionPolicy(backend="sparse")
                r,u=execute(p,policy);samples=[]
                digest=hashlib.sha256(json.dumps([(i,a.real.hex(),a.imag.hex()) for i,a in r.amplitudes],separators=(",",":")).encode()).hexdigest()
                for _ in range(9):
                    start=time.perf_counter_ns();r2,u2=execute(p,policy);samples.append(time.perf_counter_ns()-start)
                    assert r2==r and u2==u
                tracemalloc.start();r3,u3=execute(p,policy);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
                assert r3==r and u3==u
                rows.append(dict(width=n,initial_support=2**k,mode=mode,program=p.digest,amplitudes=digest,work=u.work,support=u.peak_support,samples_ns=samples,python_peak_bytes=peak))
    Path(sys.argv[1]).write_text(json.dumps({"rows":rows},indent=2)+"\n")
if __name__=="__main__":main()

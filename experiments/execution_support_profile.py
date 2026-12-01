"""PERF02/03: profile actual dense and sparse routes before changing either.

Fixed work/support caps; no fallback and no claim of total memory. Analytical
state oracle for GHZ blocks with signed phases. Timing excludes profiler.
"""
import json,math,random,statistics,sys,time,tracemalloc
from pathlib import Path
from qcontract import Circuit,ExecutionPolicy
from qcontract.execution_policy import execute
from qcontract.sparse_backend import ResourceLimit

def fixture(n,k):
    c=Circuit(n)
    # GHZ on each contiguous group. Exactly 2**k active basis states.
    groups=[tuple(range(j,n,k)) for j in range(k)]
    masks=[]
    for group in groups:
        first=group[0];c.h(first)
        for w in group[1:]:c.cx(first,w)
        c.t(first);c.z(first)
        masks.append(sum(1<<w for w in group))
    p=c.snapshot()
    expected={}
    for i in range(1<<k):
        idx=sum(mask for j,mask in enumerate(masks) if i&(1<<j))
        expected[idx]=((-1)**i.bit_count())*complex(math.cos(math.pi/4),math.sin(math.pi/4))**i.bit_count()/math.sqrt(1<<k)
    return p,expected

def check(result,usage,expected,n):
    if usage.backend=="dense":actual={i:a for i,a in enumerate(result.amplitudes) if a!=0}
    else:actual=dict(result.amplitudes)
    assert actual.keys()==expected.keys()
    delta=max(abs(actual[i]-expected[i]) for i in expected)
    assert delta<1e-10 and result.width==n
    return delta

def main():
    rows=[];rng=random.Random(42)
    cases=[(n,k) for n in (2,4,6,8,10,12) for k in sorted({1,n//2,n})]+[(n,k) for n in (16,32,64) for k in (1,4,8)]
    for n,k in cases:
        p,expected=fixture(n,k);arms={}
        order=["dense","sparse"];rng.shuffle(order)
        for backend in order:
            policy=ExecutionPolicy(backend=backend)
            try:r,u=execute(p,policy)
            except ResourceLimit as exc:
                arms[backend]=dict(status="RESOURCE_LIMIT",reason=str(exc));continue
            delta=check(r,u,expected,n);samples=[]
            for _ in range(7):
                start=time.perf_counter_ns();r2,u2=execute(p,policy);samples.append(time.perf_counter_ns()-start)
                assert r2==r and u2==u
            tracemalloc.start();r3,u3=execute(p,policy);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
            assert r3==r and u3==u
            arms[backend]=dict(status="PASS",median_ns=statistics.median(samples),samples_ns=samples,python_peak_bytes=peak,logical_work=u.work,peak_support=u.peak_support,work_unit=u.work_unit,support_unit=u.support_unit,max_amplitude_error=delta)
        assert arms["sparse"]["status"]=="PASS"
        assert arms["dense"]["status"]==("PASS" if n<=12 else "RESOURCE_LIMIT")
        rows.append(dict(width=n,groups=k,expected_support=len(expected),gates=len(p.operations),program_digest=p.digest,arms=arms))
    # Both routes must reject exhausted limits; no hidden fallback.
    p,_=fixture(6,2)
    for backend in ("dense","sparse"):
        for limits in (dict(max_work=1),dict(max_support=1)):
            try:execute(p,ExecutionPolicy(backend=backend,**limits))
            except ResourceLimit:pass
            else:raise RuntimeError("budget bypass")
    result=dict(schema="qcontract.execution-support-profile/v1",scope="actual CPU routes, explicit resource policy, analytical oracle; seven timings unprofiled and separate Python allocation peak (not RSS), not a general backend ranking",cases=rows,resource_controls=4)
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(dict(cases=len(rows),comparable=sum(all(a["status"]=="PASS" for a in r["arms"].values()) for r in rows),rows=[dict(width=r["width"],support=r["expected_support"],sparse_ms=r["arms"]["sparse"]["median_ns"]/1e6,dense_ms=r["arms"]["dense"].get("median_ns",0)/1e6 if r["arms"]["dense"]["status"]=="PASS" else None) for r in rows])))
if __name__=="__main__":main()

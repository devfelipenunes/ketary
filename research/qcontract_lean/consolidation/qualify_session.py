"""C05 persistent local subprocess; matched inputs, different API boundaries."""
import json
import pathlib
import random
import statistics
import time
from verify import Session,request
from qualify import cases
from qcontract.models import canonical
from qcontract.portable_clifford import replay

def rss(pid):
    try:
        return int(next(l for l in pathlib.Path(f"/proc/{pid}/status").read_text().splitlines()
                        if l.startswith("VmRSS:")).split()[1])*1024
    except (OSError,StopIteration,ValueError):return None

def main():
    inputs=[(p,c,raw,want,request(p.to_json(),canonical(c.to_data()),raw))
        for p,c,raw,want in cases() if c.name=="logical_x"]
    assert len(inputs)==10
    cells=[{"width":p.width,"gates":len(p.operations),"bytes":len(raw),"lean_ns":[],
            "python_ns":[],"lean_rss_bytes":[]} for p,c,raw,want,row in inputs]
    t=time.perf_counter_ns()
    with Session() as session:
        p,c,raw,want,row=inputs[0]
        assert session.query(row)=="valid:"+want
        startup=time.perf_counter_ns()-t
        pid=session.proc.pid
        for p,c,raw,want,row in inputs:assert session.query(row)=="valid:"+want
        rng=random.Random(807)
        for rep in range(9):
            order=list(range(len(inputs)));rng.shuffle(order)
            for i in order:
                p,c,raw,want,row=inputs[i]
                def py():
                    t=time.perf_counter_ns();r=replay(p,c,raw);dt=time.perf_counter_ns()-t
                    assert r.status=="valid" and r.verdict==want
                    cells[i]["python_ns"].append(dt)
                def lean():
                    t=time.perf_counter_ns();r=session.query(row);dt=time.perf_counter_ns()-t
                    assert r=="valid:"+want
                    cells[i]["lean_ns"].append(dt)
                    cells[i]["lean_rss_bytes"].append(rss(pid))
                if rep%2:py();lean()
                else:lean();py()
        # Reject malformed evidence, then prove recovery on the next request.
        p,c,raw,want,row=inputs[-1]
        assert session.query(request(p.to_json(),canonical(c.to_data()),raw+b" "))=="invalid"
        assert session.query(row)=="valid:"+want
        assert session.query(request(p.to_json(),canonical(c.to_data()),raw,len(p.operations)-1))=="exhausted"
        assert session.query(row)=="valid:"+want
    for c in cells:
        for k in ("lean_ns","python_ns"):c[k.replace("_ns","_median_ns")]=statistics.median(c[k])
    result={"scope":"Shared Linux CI; persistent Lean IPC vs in-process Python replay; excludes request encoding from timed paths, no general speed ratio. RSS snapshots not peak or leak test.",
        "startup_and_first_ns":startup,"cells":cells,"pairs":90,"recovery_controls":4}
    pathlib.Path("session-results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result)
if __name__=="__main__":main()

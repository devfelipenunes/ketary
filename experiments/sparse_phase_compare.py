import json,statistics,sys
from pathlib import Path
a,b,c,d=[json.loads(Path(p).read_text())["rows"] for p in sys.argv[1:5]]
rows=[]
for x,y,z,w in zip(a,b,c,d,strict=True):
    keys=("width","initial_support","mode","program","amplitudes","work","support")
    assert all(tuple(r[k] for k in keys)==tuple(x[k] for k in keys) for r in (y,z,w))
    base=statistics.median(x["samples_ns"]+w["samples_ns"]);cand=statistics.median(y["samples_ns"]+z["samples_ns"])
    rows.append(dict(width=x["width"],support=x["support"],mode=x["mode"],before_ms=base/1e6,after_ms=cand/1e6,speedup=base/cand,before_python_peak=max(x["python_peak_bytes"],w["python_peak_bytes"]),after_python_peak=max(y["python_peak_bytes"],z["python_peak_bytes"])))
result=dict(schema="qcontract.sparse-phase-recheck/v1",scope="same runner ABBA, exact amplitude hex hashes and usage, separate Python allocation peak, not total RSS",rows=rows,median_speedup=statistics.median(r["speedup"] for r in rows),wins=sum(r["speedup"]>1 for r in rows))
Path(sys.argv[5]).write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result))

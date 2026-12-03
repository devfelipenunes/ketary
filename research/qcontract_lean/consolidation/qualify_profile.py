"""E02 diagnostic: time disjoint Lean stages of admitted native replay.

The whole reference check is timed separately; stage sums omit program
and claim decoding and IPC. Do not infer cause from uninstrumented timing.
"""
import json,os,pathlib,random,statistics,subprocess
from verify import request
from qcontract.models import Observable,Operation,ProgramIR,canonical
from qcontract.contracts import Claim
from qcontract.wide_clifford import image
from qcontract.portable_clifford import produce,replay

STAGES=("parse_ns","extract_ns","canonical_ns","bounds_ns","replay_ns","reference_ns")
def main():
    inputs=[]
    for n in (8,64,1024):
        for depth in (28,224):
            p=ProgramIR(n,tuple(Operation("h",(i%n,)) for i in range(depth)))
            for mask in ("small","wide"):
                x=z=0 if mask=="small" else 2**n-1
                a=Observable(n,x,z,0);b=image(p,a).image
                c=Claim("profile","transition",a,b);raw=produce(p,c)
                assert replay(p,c,raw).status=="valid"
                inputs.append(({"width":n,"gates":depth,"mask":mask,"bytes":len(raw),
                    **{s:[] for s in STAGES}},request(p.to_json(),canonical(c.to_data()),raw,framed=True)))
    order=list(range(len(inputs)))*7
    random.Random(807).shuffle(order)
    # Warm each cell once. Match output cardinality and dimensions.
    schedule=list(range(len(inputs)))+order
    run=subprocess.run([os.environ["QCONTRACT_LEAN_BINARY"],"--profile"],
        input=b"".join(inputs[i][1] for i in schedule),capture_output=True,check=True,timeout=180)
    lines=[l for l in run.stdout.decode("ascii").splitlines() if l.startswith("PROFILE_NS,")]
    assert len(lines)==len(schedule),(len(lines),len(schedule))
    for j,(i,line) in enumerate(zip(schedule,lines)):
        cell,_=inputs[i]
        n,depth,size,*times=map(int,line.split(",")[1:])
        assert (n,depth,size)==(cell["width"],cell["gates"],cell["bytes"])
        assert len(times)==len(STAGES)
        if j>=len(inputs):
            for stage,t in zip(STAGES,times):cell[stage].append(t)
    for cell,_ in inputs:
        for stage in STAGES:cell[stage.replace("_ns","_median_ns")]=statistics.median(cell[stage])
    report={"scope":"Native instrumented diagnostic, 12 cells, seven observations each. Disjoint certificate stages; reference includes full verifier excluding IPC. Same admitted bytes, no optimization claim.",
        "observations":len(order),"cells":[c for c,_ in inputs]}
    pathlib.Path("parser-profile-results.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report)
if __name__=="__main__":main()

"""E02 held-out mixed Clifford cases, fixed size heuristic and three-way differential.
Threshold chosen from earlier all-H pilot; no retuning on this corpus.
"""
import copy,json,pathlib,random,statistics,time
from verify import request,Session
from qcontract.models import Observable,Operation,ProgramIR,canonical
from qcontract.contracts import Claim
from qcontract.portable_clifford import produce,replay
from qcontract.wide_clifford import image

def main():
    rng=random.Random(391807)
    specs=[(96,57,80),(128,225,96),(128,225,127),(192,225,129),
           (257,333,192),(512,333,255),(768,511,385),(1024,511,63),
           (1024,511,129),(1024,511,768),(1024,4096,1024),
           (64,4096,64),(1024,4096,0),(1024,4095,192)]
    cells=[];controls=[]
    for idx,(n,depth,bits) in enumerate(specs):
        # Restrict mixed gates to the active span so small-mask cases stay small.
        active=max(2,bits)
        ops=[]
        for _ in range(depth):
            g=rng.choice(("h","s","sdg","x","z","cx"))
            wires=tuple(rng.sample(range(active),2 if g=="cx" else 1))
            ops.append(Operation(g,wires))
        p=ProgramIR(n,tuple(ops))
        x=rng.getrandbits(bits);z=rng.getrandbits(bits)
        if bits:x|=1<<(bits-1);z|=1<<(bits-1)
        a=Observable(n,x,z,idx%2);good=image(p,a).image
        b=good if idx%2==0 else Observable(n,good.x,good.z,good.sign^1)
        c=Claim("heldout_"+str(idx),"transition",a,b)
        raw=produce(p,c);want="PASS" if idx%2==0 else "FAIL"
        assert raw is not None
        rr=replay(p,c,raw);assert rr.status=="valid" and rr.verdict==want
        pb=p.to_json();cb=canonical(c.to_data())
        row=request(pb,cb,raw,framed=True)
        selected="fast" if len(raw)>=8192 and len(raw)>=3*len(pb) else "reference"
        cells.append(({"width":n,"gates":depth,"initial_bits":bits,"certificate_bytes":len(raw),
                       "program_bytes":len(pb),"selected":selected,"verdict":want,
                       "reference_ns":[],"fast_ns":[],"adaptive_ns":[]},row,"valid:"+want))
        obj=json.loads(raw)
        variants=[raw+b" ",raw.replace(b'"trace":',b'"trace":[],"trace":',1)]
        for k,value in (("program_digest","0"*64),("verdict","FAIL" if want=="PASS" else "PASS"),("width",n+1)):
            q=copy.deepcopy(obj);q[k]=value;variants.append(canonical(q))
        q=copy.deepcopy(obj);q["trace"][depth//2][2]^=1;variants.append(canonical(q))
        q=copy.deepcopy(obj);q["trace"][0][0]=2**n;variants.append(canonical(q))
        q=copy.deepcopy(obj);q["trace"].pop();variants.append(canonical(q))
        for bad in variants:controls.append((request(pb,cb,bad,framed=True),"invalid"))
        controls.append((request(pb,cb,raw,budget=depth-1,framed=True),"exhausted"))
    with Session(framed=True,fast=False,adaptive=False) as ref,Session(framed=True,fast=True,adaptive=False) as fast,Session(framed=True,fast=False,adaptive=True) as adapt:
        sessions=[("reference_ns",ref),("fast_ns",fast),("adaptive_ns",adapt)]
        for cell,row,want in cells:
            for _,session in sessions:assert session.query(row)==want
        for rep in range(5):
            order=list(range(len(cells)));rng.shuffle(order)
            for i in order:
                cell,row,want=cells[i];modes=sessions.copy();rng.shuffle(modes)
                for key,session in modes:
                    t=time.perf_counter_ns();got=session.query(row);elapsed=time.perf_counter_ns()-t
                    assert got==want;cell[key].append(elapsed)
        for row,want in controls:
            for _,session in sessions:assert session.query(row)==want
    for cell,_,_ in cells:
        for k in ("reference_ns","fast_ns","adaptive_ns"):
            cell[k.replace("_ns","_median_ns")]=statistics.median(cell[k])
        # Report regression rather than selecting thresholds on held-out data.
        cell["adaptive_over_reference"]=cell["adaptive_median_ns"]/cell["reference_median_ns"]
    report={"scope":"Held-out deterministic mixed Clifford circuits; same native binary, warmed IPC, shared CI. Both readers opt-in; no codec-equivalence proof.",
        "heuristic":"certificate_bytes >= 8192 and >= 3*program_bytes",
        "cells": [c for c,_,_ in cells],"triplets":5*len(cells),"control_triplets":len(controls)}
    pathlib.Path("adaptive-results.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report)
if __name__=="__main__":main()

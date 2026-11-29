"""External exact Clifford comparison; no performance superiority claim."""
import importlib.metadata as md
import json
import pathlib
import random
import sys
import time
import stim
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from research.qcontract_v0.models import ProgramIR,Operation,Observable
from research.qcontract_v0.wide_clifford import image

WIDTHS=(64,128,256,512,1024)
FAMILIES=("ghz","graph","random","inverse","basis")
GATES=("h","s","sdg","x","z","cx")
NAMES={"h":"H","s":"S","sdg":"S_DAG","x":"X","z":"Z","cx":"CX"}

def program(n,family,seed):
    rng=random.Random(seed)
    if family=="ghz":
        ops=[Operation("h",(0,))]+[Operation("cx",(0,i)) for i in range(1,n)]
    elif family=="graph":
        ops=[Operation("h",(i,)) for i in range(n)]
        for i in range(n-1):
            ops.extend((Operation("h",(i+1,)),Operation("cx",(i,i+1)),Operation("h",(i+1,))))
    elif family=="basis":
        ops=[Operation("x",(i,)) for i in range(0,n,2)]+[Operation("cx",(i,i+1)) for i in range(0,n-1,2)]
    else:
        ops=[]
        for _ in range(4*n):
            g=rng.choice(GATES)
            ops.append(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))))
    p=ProgramIR(n,tuple(ops))
    return p.then(p.adjoint()) if family=="inverse" else p

def to_stim(o):
    text="".join(("I","X","Z","Y")[((o.x>>i)&1)+2*((o.z>>i)&1)] for i in range(o.width))
    return stim.PauliString(("-" if o.sign else "+")+text)

def from_stim(p,n):
    if p.sign not in (1,-1):raise ValueError("not Hermitian")
    x=z=0
    for i in range(n):
        a=p[i]
        if a in (1,2):x|=1<<i
        if a in (2,3):z|=1<<i
    return Observable(n,x,z,int(p.sign==-1))

def main():
    rows=[]
    for n in WIDTHS:
        for family in FAMILIES:
            for seed in (17,31,79):
                p=program(n,family,seed)
                rng=random.Random(seed+n)
                obs=(Observable(n,(1<<n)-1,0),Observable(n,0,1|(1<<(n-1))),
                     Observable(n,rng.getrandbits(n),rng.getrandbits(n),1),
                     Observable(n,rng.getrandbits(n),rng.getrandbits(n)))
                circuit=stim.Circuit()
                # Identity explicitly preserves inactive trailing wires.
                circuit.append("I",[n-1])
                for op in p.operations:circuit.append(NAMES[op.gate],list(op.wires))
                start=time.perf_counter_ns()
                tableau=stim.Tableau.from_circuit(circuit).inverse()
                prep=time.perf_counter_ns()-start
                for i,o in enumerate(obs):
                    start=time.perf_counter_ns();actual=image(p,o);ours=time.perf_counter_ns()-start
                    s=to_stim(o)
                    start=time.perf_counter_ns();result=tableau(s);external=time.perf_counter_ns()-start
                    expected=from_stim(result,n)
                    rows.append({"width":n,"family":family,"seed":seed,"query":i,
                                 "digest":p.digest,"gates":len(p.operations),
                                 "match":actual.status=="PASS" and actual.image==expected,
                                 "stim_preparation_ns":prep,"stim_query_ns":external,
                                 "qcontract_query_ns":ours})
    print(json.dumps({"stim":md.version("stim"),"scope":"exact signed Pauli image; uncontrolled shared runner; prep separate", "rows":rows},indent=2))
    if not all(r["match"] for r in rows):raise SystemExit(1)
if __name__=="__main__":main()

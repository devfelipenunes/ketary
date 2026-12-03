"""Check canonical global action and mixed-position circuits against exact integer oracle."""
import json
import pathlib
import runpy
import sys
from functools import lru_cache
from qcontract.models import Observable,Operation,ProgramIR
from qcontract.wide_clifford import image
oracle=runpy.run_path(str(pathlib.Path(__file__).with_name("qualify_spectator.py")))
pauli=oracle["pauli"];gate=oracle["gate"]
WIDTHS=(2,3,4);SEEDS=(0,1,7)
def initial(n,seed):
    return ((seed*17+3)%(1<<n),(seed*23+5)%(1<<n),seed%2),tuple((k%7-3,(3*k+seed)%11-5) for k in range(1<<n))
def ops(n):
    a,b,m=0,n-1,n//2
    return [("h",a,b),("cx",b,a),("s",b,a),("cx",a,b)]+([("cx",a,m)] if a!=m else [])+[("sdg",a,b),("x",b,a),("z",a,b)]
def circuit(v,gs):
    for g,c,t in reversed(gs):v=gate(v,g,c,t)
    return v
@lru_cache(maxsize=None)
def circuit_reference(n,seed):
    mask,v=initial(n,seed);gs=ops(n)
    p=ProgramIR(n,tuple(Operation(g,(c,t) if g=="cx" else (c,)) for g,c,t in reversed(gs)))
    r=image(p,Observable(n,*mask),certificate=True);assert r.status=="PASS"
    goal=r.image.mask_for(n)
    lhs=circuit(pauli(v,*goal),gs);rhs=pauli(circuit(v,gs),*mask)
    assert lhs==rhs,(n,seed)
    return goal,lhs
@lru_cache(maxsize=None)
def factor_reference(n,seed):
    mask,v=initial(n,seed);return pauli(v,*mask)
def run(log):
    cf=[];ff=[];rows=[]
    for line in pathlib.Path(log).read_text(encoding="utf-8").splitlines():
        if line.startswith("GLOBAL_CIRCUIT,"):
            _,*v=line.split(",");n,seed,k,x,z,s,lr,li,rr,ri=map(int,v)
            goal,ref=circuit_reference(n,seed)
            assert (x,z,s)==goal and (lr,li)==(rr,ri)==ref[k]
            cf.append((n,seed,k));rows.append({"kind":"circuit","key":cf[-1],"goal":goal,"coordinate":[lr,li]})
        elif line.startswith("GLOBAL_FACTOR,"):
            _,*v=line.split(",");n,c,t,seed,k,lr,li,rr,ri=map(int,v)
            assert (lr,li)==(rr,ri)==factor_reference(n,seed)[k]
            ff.append((n,c,t,seed,k));rows.append({"kind":"factor","key":ff[-1],"coordinate":[lr,li]})
    assert cf==[(n,s,k) for n in WIDTHS for s in SEEDS for k in range(1<<n)]
    assert ff==[(n,c,t,s,k) for n in WIDTHS for s in SEEDS for c in range(n) for t in range(n) if c!=t for k in range(1<<n)]
    result={"scope":"Finite exact integer differential, not complex embedding or Python refinement","circuit_cases":circuit_reference.cache_info().currsize,"circuit_coordinates":len(cf),"factor_coordinates":len(ff),"rows":rows}
    pathlib.Path("lean-global-differential.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print({k:v for k,v in result.items() if k!="rows"})
if __name__=="__main__":run(sys.argv[1])

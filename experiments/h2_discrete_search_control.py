"""Independent bounded breadth search control, then replay on both real SDKs.

Preserve the original beam-search pilot; this is a separate post-hoc
engineering experiment, not a pre-registered comparison.
"""
import json,math,runpy,sys,time
from pathlib import Path

def children(p):
    x,y,z=p;a=math.sqrt(.5)
    return (("h",(z,-y,x)),("s",(-y,x,z)),("sdg",(y,-x,z)),
            ("t",(a*(x-y),a*(x+y),z)),("tdg",(a*(x+y),a*(y-x),z)),
            ("x",(x,-y,-z)),("z",(-x,-y,z)))

def need(ok,msg):
    if not ok:raise RuntimeError(msg)

def main():
    original,out=map(Path,sys.argv[1:])
    baseline=json.loads(original.read_text());rows=baseline["rows"]
    ns=runpy.run_path(str(Path(__file__).with_name("h2_application_pilot.py")))
    front=[((0.,0.,1.),())];seen={(0.,0.,1.)}
    best=[(r["rhf_total_ha"],()) for r in rows];history=[]
    start=time.perf_counter_ns()
    for depth in range(1,25):
        nxt=[]
        for p,w in front:
            for g,q in children(p):
                k=tuple(round(v,9) for v in q)
                if k in seen:continue
                seen.add(k);nw=w+(g,);nxt.append((q,nw))
                for i,r in enumerate(rows):
                    co=r["coefficients_ha"];energy=co["II"]+co["IZ"]*q[2]+co["XX"]*q[0]
                    if energy<best[i][0]:best[i]=(energy,nw)
        front=nxt
        errors=[b[0]-r["fci_total_ha"] for b,r in zip(best,rows)]
        history.append(dict(depth=depth,unique_states=len(seen),error_ha=errors))
        if all(e<=.0016 for e in errors) or len(seen)>200000:break
    elapsed=time.perf_counter_ns()-start
    result=[]
    for (energy,word),r in zip(best,rows):
        coeff=[r["coefficients_ha"][k] for k in ("II","IZ","XX")]
        x=ns["energy_qiskit"](word,coeff);y=ns["energy_qcontract"](word,coeff)
        need(abs(x[0]-energy)<1e-9 and abs(y[0]-energy)<1e-9,"independent search energy differs")
        need(abs(x[2]-1)<1e-9 and abs(y[2]-1)<1e-9,"sector parity")
        error=y[0]-r["fci_total_ha"]
        result.append(dict(distance_angstrom=r["distance_angstrom"],word=word,depth=len(word),fci_total_ha=r["fci_total_ha"],original_beam_error_ha=r["qcontract_discrete"]["error_ha"],independent_energy_ha=energy,qiskit_energy_ha=x[0],qcontract_energy_ha=y[0],error_ha=error,chemical_accuracy=abs(error)<=.0016,verification=ns["verify_probe"](word)))
    record=dict(schema="qcontract.h2-search-control/v1",scope="post-hoc numerical Bloch search with approximate state deduplication, replay on actual SDKs; not a general optimizer or new SDK feature",states=len(seen),search_elapsed_ns=elapsed,history=history,rows=result)
    out.write_text(json.dumps(record,indent=2)+"\n")
    print(json.dumps(record))
if __name__=="__main__":main()

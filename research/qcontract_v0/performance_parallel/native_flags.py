"""Same-host native compile flags, frozen Lean checkout and fixed SDK wheel."""
import os,sys,pathlib,json,random,statistics,time,subprocess,hashlib
from qcontract.models import ProgramIR,Operation,Observable,canonical
from qcontract.contracts import Claim
from qcontract.wide_clifford import image
from qcontract.portable_clifford import produce
sys.path.insert(0,str(pathlib.Path(sys.argv[1]).resolve()/"research/qcontract_lean/consolidation"))
from verify import request,Session
def main():
    rng=random.Random(81108);rows=[];controls=0
    binaries={key:str(pathlib.Path(value).resolve()) for key,value in (("O2",sys.argv[2]),("candidate",sys.argv[3]))}
    for n,d in ((8,100),(129,1000),(1024,4096)):
        p=ProgramIR(n,tuple(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))) for g in (rng.choice(("h","s","sdg","x","z","cx")) for _ in range(d))))
        a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),0);b=image(p,a).image
        for fail in (False,True):
            c=Claim("flags","transition",a,Observable(n,b.x,b.z,b.sign^int(fail)))
            raw=produce(p,c);pb=p.to_json();cb=canonical(c.to_data());row=request(pb,cb,raw,framed=True)
            cases=[(row,"valid:"+("FAIL" if fail else "PASS")),(request(pb,cb,raw+b" ",framed=True),"invalid"),(request(pb,cb,raw,budget=d-1,framed=True),"exhausted")]
            sessions={}
            try:
                for k,exe in binaries.items():
                    os.environ["QCONTRACT_LEAN_BINARY"]=exe
                    sessions[k]=Session(framed=True,fast=True,adaptive=False).__enter__()
                    for data,want in cases:assert sessions[k].query(data)==want;controls+=1
                samples={k:[] for k in binaries}
                for _ in range(7):
                    order=list(binaries);rng.shuffle(order)
                    for k in order:
                        t=time.perf_counter_ns();assert sessions[k].query(row)==cases[0][1];samples[k].append(time.perf_counter_ns()-t)
                rows.append({"width":n,"gates":d,"verdict":cases[0][1],"samples_ns":samples,"median_ns":{k:statistics.median(v) for k,v in samples.items()}})
            finally:
                for session in sessions.values():session.__exit__(None,None,None)
    pathlib.Path(sys.argv[4]).write_text(json.dumps({"scope":"same generated C, paired native flags, warmed framed-fast IPC; Linux only","controls":controls,"binaries":{k:{"size":pathlib.Path(v).stat().st_size,"sha256":hashlib.file_digest(open(v,"rb"),"sha256").hexdigest()} for k,v in binaries.items()},"rows":rows},indent=2)+"\n")
if __name__=="__main__":main()

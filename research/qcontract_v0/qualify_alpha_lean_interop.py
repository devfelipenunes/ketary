"""Verify the exact qualified Alpha wheel against a trusted pinned Lean binary.
Linux x86-64 only. Research harness, not a runtime adapter or authenticity proof.
Run with installed Python 3.12; artifact hashes supplied below are fixed
for this evidence reproduction, not an automatic download.
"""
import hashlib, json, pathlib, random, statistics, subprocess, sys, time, platform
from qcontract.models import ProgramIR, Operation, Observable, canonical
from qcontract.contracts import Claim
from qcontract.wide_clifford import image
from qcontract.portable_clifford import produce, replay

EXPECTED = "bc76babf1e9faa005fff0914b505747a53c217ccff9f7ec39888b13cb7e03a73"

def main():
    exe,out = map(pathlib.Path,sys.argv[1:])
    exe=exe.resolve(strict=True)
    if sys.platform!="linux" or platform.machine() not in ("x86_64","AMD64"):
        raise SystemExit("qualified artifact is Linux x86-64 only")
    with exe.open("rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==EXPECTED
    rng=random.Random(81805);rows=[];checks=0
    for n,d in ((1,0),(1,1),(8,100),(64,1000),(129,1000),(1024,4096)):
        for fail in (False,True):
            gates=("h","s","sdg","x","z","cx") if n>1 else ("h","s","sdg","x","z")
            p=ProgramIR(n,tuple(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))) for g in (rng.choice(gates) for _ in range(d))))
            a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2));b=image(p,a).image
            c=Claim("alpha-lean","transition",a,Observable(n,b.x,b.z,b.sign^fail));raw=produce(p,c)
            pb=p.to_json();cb=canonical(c.to_data());h=hashlib.sha256(pb).hexdigest().encode()
            def native(cert,budget=2_000_000,mode="--framed-adaptive",claim=cb):
                row=b"\n".join((str(budget).encode(),h,pb,claim,cert))+b"\n"
                proc=subprocess.run([str(exe),mode],input=row,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15,check=True)
                allowed={b"valid:PASS\n",b"valid:FAIL\n",b"invalid\n",b"exhausted\n"}
                assert proc.stdout in allowed and not proc.stderr
                return proc.stdout.decode("ascii").strip()
            expected="valid:"+replay(p,c,raw).verdict
            assert native(raw)==expected and native(raw,mode="--framed")==expected;checks+=2
            assert native(raw+b" ")=="invalid";checks+=1
            assert native(raw,claim=canonical(Claim("other","transition",c.after,c.before).to_data()))=="invalid";checks+=1
            if d>1:assert native(raw,budget=d-1)=="exhausted";checks+=1
            samples={"python":[],"lean_adaptive":[]}
            for _ in range(3):
                order=list(samples);rng.shuffle(order)
                for route in order:
                    t=time.perf_counter_ns();r=native(raw) if route=="lean_adaptive" else "valid:"+replay(p,c,raw).verdict
                    samples[route].append(time.perf_counter_ns()-t);assert r==expected
            rows.append({"width":n,"gates":d,"verdict":expected,"certificate_bytes":len(raw),"samples_ns":samples,"median_ms":{k:statistics.median(v)/1e6 for k,v in samples.items()}})
    out.write_text(json.dumps({"scope":"trusted pinned Linux artifact; one-shot subprocess startup included; no runtime promotion","lean_sha256":EXPECTED,"python":sys.version,"checks":checks,"rows":rows},indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()

"""Matched Clifford circuit equivalence up to global phase, QCEC comparison.

QContract compares every signed X/Z generator image; QCEC uses its own
DD tolerance and returns its own status. This is correctness evidence on
a frozen corpus, not identical arithmetic guarantees or controlled timing.
"""
import importlib.metadata as md
import json,pathlib,random,sys,time
from mqt import qcec
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from research.qcontract_v0.models import ProgramIR,Operation,Observable
from research.qcontract_v0.wide_clifford import image
from research.qcontract_v0.qiskit_adapter import to_qiskit

def check(a,b):
    n=a.width
    for i in range(n):
        for x,z in ((1<<i,0),(0,1<<i)):
            p=Observable(n,x,z)
            u=image(a,p);v=image(b,p)
            if u.status!="PASS" or v.status!="PASS":return "INCONCLUSIVE"
            if u.image!=v.image:return "FAIL"
    return "PASS"

def classify(raw):
    value=str(raw).split(".")[-1].lower()
    if value in ("equivalent","equivalent_up_to_global_phase"):return "PASS"
    if value=="not_equivalent":return "FAIL"
    return "INCONCLUSIVE"

def main():
    rows=[]
    for n in (2,4,8,16):
        for seed in (17,31,79):
            rng=random.Random(seed+n)
            ops=[]
            for _ in range(4*n):
                g=rng.choice(("h","s","sdg","x","z","cx"))
                ops.append(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))))
            a=ProgramIR(n,tuple(ops))
            def tail(*gates):return ProgramIR(n,tuple(Operation(g,(0,)) for g in gates))
            pairs=(("inverse-pair",a.then(tail("s","sdg")),"PASS"),
                   ("global-phase",a.then(tail("x","z","x","z")),"PASS"),
                   ("observable-mutant",a.then(tail("x")),"FAIL"))
            for case,b,expected in pairs:
                start=time.perf_counter_ns();ours=check(a,b);ours_ns=time.perf_counter_ns()-start
                qa,qb=to_qiskit(a),to_qiskit(b)
                start=time.perf_counter_ns()
                result=qcec.verify(qa,qb,method="alternating",timeout=5)
                qcec_ns=time.perf_counter_ns()-start
                raw=result.equivalence
                external=classify(getattr(raw,"name",str(raw)))
                rows.append({"width":n,"seed":seed,"case":case,"source":a.digest,"target":b.digest,
                    "expected":expected,"qcontract":ours,"qcec":external,"qcec_raw":str(raw),
                    "qcontract_ns":ours_ns,"qcec_ns":qcec_ns})
    print(json.dumps({"scope":"up to global phase, Clifford only, QCEC DD tolerance differs; shared runner",
        "versions":{x:md.version(x) for x in ("mqt.qcec","qiskit")},
        "qcec_options":{"method":"alternating","timeout":5},"rows":rows},indent=2))
    if any(r["qcontract"]!=r["expected"] or r["qcec"] not in (r["expected"],"INCONCLUSIVE") for r in rows):
        raise SystemExit(1)
    if not any(r["qcec"]=="PASS" for r in rows) or not any(r["qcec"]=="FAIL" for r in rows):
        raise SystemExit(1)
if __name__=="__main__":main()

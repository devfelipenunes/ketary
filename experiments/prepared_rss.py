"""Isolated process peak RSS and logical quota controls, Linux shared runner."""
import json,sys,subprocess,resource,time,runpy
from pathlib import Path
from qcontract_v0_preview import Circuit,Observable,ContractIR,state_eigen,verify

scope=runpy.run_path(str(Path(__file__).with_name("prepared_clifford_profile.py")))
Prepared=scope["Prepared"];prepared_verify=scope["prepared_verify"]

def rss():return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss

def worker(width,gates,route):
    initial=rss();c=Circuit(width)
    # Identity pairs preserve all-zero Z eigenstate.
    for i in range(gates//2):
        w=i%width;c.h(w).h(w)
    p=c.snapshot()
    plan=ContractIR(width,tuple(state_eigen(f"Z{i}",observable=Observable(width,0,1<<i)) for i in range(2)))
    after_build=rss()
    t=time.perf_counter_ns()
    if route=="prepared":
        a=Prepared(p);out=prepared_verify(a,plan)
        limited=prepared_verify(a,plan,max_work=1)
    else:
        out=verify(p,plan);limited=verify(p,plan,max_work=1)
    elapsed=(time.perf_counter_ns()-t)/1e6
    assert [v.status for v in out]==["PASS","PASS"] and [v.logical_work for v in out]==[gates,gates]
    assert [v.status for v in limited]==["INCONCLUSIVE","INCONCLUSIVE"]
    return {"width":width,"gates":gates,"route":route,"initial_peak_rss_kib":initial,"build_peak_rss_kib":after_build,
            "total_peak_rss_kib":rss(),"elapsed_ms":elapsed,"digest":p.digest}

def main():
    if len(sys.argv)>1:
        print(json.dumps(worker(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3])));return
    rows=[]
    for n in (64,1024):
        for gates in (10000,100000):
            for route in ("current","prepared"):
                for rep in range(3):
                    row=json.loads(subprocess.check_output([sys.executable,"-I",__file__,str(n),str(gates),route],text=True,timeout=90))
                    row["rep"]=rep;rows.append(row)
            assert len({r["digest"] for r in rows if r["width"]==n and r["gates"]==gates})==1
    print(json.dumps({"scope":"separate Linux processes, high-water RSS includes imports and build, not hard cap or dedicated host; 2 claims identity pairs, construction excluded from elapsed_ms","rows":rows},indent=2))
if __name__=="__main__":main()

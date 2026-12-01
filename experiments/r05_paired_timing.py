"""Paired AB/BA benchmark with persistent, separately installed workers."""
import json,sys,subprocess,random,statistics,os
from pathlib import Path
def ask(p,v):
    p.stdin.write(json.dumps(v)+"\n");p.stdin.flush()
    line=p.stdout.readline()
    if not line:raise RuntimeError("worker exited")
    return json.loads(line)
def main(a,b,out):
    rng=random.Random(2026120617);workers={}
    for k,exe in (("base",a),("candidate",b)):
        workers[k]=subprocess.Popen([exe,"-I",str(Path(__file__).with_name("r05_timing_worker.py").resolve())],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    rows=[]
    try:
        for w in (16,32,64,192,512,1024):
            for fam in ("chain","layered"):
                ops=[("h",i) for i in range(w)]+[("cx",i,i+1) for i in range(w-1)]
                if fam=="layered":
                    for _ in range(3*w):
                        g=rng.choice(("h","s","sdg","x","z","cx"));ops.append((g,*rng.sample(range(w),2 if g=="cx" else 1)))
                for n in (1,8,32,64):
                    for density in ("sparse","dense"):
                        qs=[(1<<rng.randrange(w),0,rng.randrange(2)) if density=="sparse" else (rng.getrandbits(w),rng.getrandbits(w),rng.randrange(2)) for _ in range(n)]
                        fixture={"op":"load","width":w,"ops":ops,"qs":qs}
                        assert ask(workers["base"],fixture)==ask(workers["candidate"],fixture)
                        loops=16 if len(ops)*n<512 else 4 if len(ops)*n<8192 else 1
                        req={"op":"measure","loops":loops}
                        for _ in range(2):
                            assert ask(workers["base"],req)["summary"]==ask(workers["candidate"],req)["summary"]
                        samples=[]
                        # Alternate order, randomize initial direction; 20 balanced pairs.
                        first=rng.randrange(2)
                        for i in range(20):
                            order=["base","candidate"] if (i+first)%2==0 else ["candidate","base"]
                            v={k:ask(workers[k],req) for k in order}
                            assert v["base"]["summary"]==v["candidate"]["summary"]
                            samples.append({"order":order,**v})
                        eligible=any(x["candidate"]["basis"] for x in samples)
                        assert all(bool(x["candidate"]["basis"])==eligible for x in samples)
                        ratio={k:statistics.median(x["base"][k]/x["candidate"][k] for x in samples) for k in ("cold_ns","warm_ns")}
                        rows.append({"width":w,"family":fam,"n":n,"density":density,"basis":eligible,"loops":loops,"median_paired_ratio":ratio,"samples":samples})
    finally:
        for p in workers.values():p.stdin.close();p.wait(timeout=30)
    eligible=[r for r in rows if r["basis"]];other=[r for r in rows if not r["basis"]]
    losses=[{k:r[k] for k in ("width","family","n","density","median_paired_ratio")} for r in other if min(r["median_paired_ratio"].values())<0.9]
    report={"schema":"qcontract.r05-paired-timing/v1","workloads":len(rows),"pairs":sum(len(r["samples"]) for r in rows),"eligible":len(eligible),"eligible_median_ratio":{k:statistics.median(r["median_paired_ratio"][k] for r in eligible) for k in ("cold_ns","warm_ns")},"eligible_wins":{k:sum(r["median_paired_ratio"][k]>1 for r in eligible) for k in ("cold_ns","warm_ns")},"noneligible_losses_below_0_9":losses,"noneligible_min":{k:min(r["median_paired_ratio"][k] for r in other) for k in ("cold_ns","warm_ns")},"rows":rows,"scope":"AB/BA balanced, 20 matched pairs, warmup, persistent installed workers, shared CI not dedicated host; thresholds descriptive not a safety gate"}
    Path(out).write_text(json.dumps(report));print(json.dumps({k:v for k,v in report.items() if k!="rows"}))
if __name__=="__main__":main(*sys.argv[1:])

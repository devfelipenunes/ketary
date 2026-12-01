"""Matched lifecycle calibration on the installed candidate (not human time)."""
import json,random,statistics,sys,time,tokenize,io
from pathlib import Path
from qcontract import Circuit,ContractIR,compile_checked,run_checked
from qcontract.next_session import VerificationSession

EXPLICIT="""from qcontract import Circuit, ContractIR, compile_checked, run_checked
from qcontract.next_session import VerificationSession
def solve(intent,program):
    session = VerificationSession()
    session.evaluate(program,intent,engine="wide-clifford",evidence=True).require(evidence=True)
    artifact = compile_checked(program,intent)
    session.evaluate(artifact.program,intent,engine="wide-clifford",evidence=True).require(evidence=True)
    session.evaluate(artifact.source,intent,engine="wide-clifford",evidence=True).require(evidence=True)
    session.evaluate(artifact.program,intent,engine="wide-clifford",evidence=True).require(evidence=True)
    result = run_checked(artifact,intent)
    return artifact,result
"""
BOUND="""from qcontract import Circuit, ContractIR
from qcontract.next_session import VerificationSession
def solve(intent,program):
    flow = VerificationSession().bind(intent)
    artifact = flow.compile(program)
    result = flow.run(artifact)
    return artifact,result
"""
# Separate baseline omits portable source/target evidence, not an assurance-equivalent arm.
VERDICT="""from qcontract import Circuit, ContractIR, compile_checked, run_checked
def solve(intent,program):
    artifact = compile_checked(program,intent)
    return artifact,run_checked(artifact,intent)
"""
def tokens(s):
    excluded={tokenize.COMMENT,tokenize.NL,tokenize.NEWLINE,tokenize.INDENT,tokenize.DEDENT,tokenize.ENDMARKER}
    return sum(x.type not in excluded for x in tokenize.generate_tokens(io.StringIO(s).readline))
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def fixture(n,extra):
    intent=ContractIR.states(n, **{"all-X":"X"*n,"pair-Z":"I"*(n-2)+"ZZ"})
    c=Circuit(n).h(0)
    for i in range(1,n):c.cx(0,i)
    for _ in range(extra):c.h(n-1).h(n-1)
    return intent,c.snapshot()
def main():
    sources={"explicit_strict":EXPLICIT,"bound_strict":BOUND,"verdict_only":VERDICT}
    fns={}
    for k,v in sources.items():
        env={};exec(compile(v,k,"exec"),env);fns[k]=env["solve"]
    rows=[]
    for n in (2,8,32,64):
        for extra in (0,8):
            intent,p=fixture(n,extra);expected=fns["explicit_strict"](intent,p)
            samples={k:[] for k in fns};rng=random.Random(812+n+extra)
            for _ in range(9):
                order=list(fns);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();got=fns[k](intent,p);elapsed=time.perf_counter_ns()-start
                    require(got==expected,"artifact or numerical result drift")
                    samples[k].append(elapsed)
            rows.append(dict(width=n,extra_inverse_pairs=extra,intent=intent.digest,program=p.digest,compiled=expected[0].program.digest,samples_ns=samples,medians_ms={k:statistics.median(v)/1e6 for k,v in samples.items()}))
    result=dict(schema="qcontract.bound-lifecycle-calibration/v1",scope="same candidate and guarantees for strict arms; verdict-only separate; authored helper source counts, not human time",source_metrics={k:dict(tokens=tokens(v),lines=len(v.splitlines()),characters=len(v),source=v) for k,v in sources.items()},rows=rows)
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({"scenarios":len(rows),"samples":sum(len(v) for r in rows for v in r["samples_ns"].values()),"tokens":{k:tokens(v) for k,v in sources.items()},"median_of_case_medians_ms":{k:statistics.median(r["medians_ms"][k] for r in rows) for k in fns}}))
if __name__=="__main__":main()

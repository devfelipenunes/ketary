"""Recompute manuscript row totals from fresh or archived experiment payloads."""
import json,sys
from pathlib import Path
def require(ok,why):
    if not ok:raise RuntimeError(why)
def load(root,name):return json.loads((root/name).read_text(encoding="utf-8"))
def main():
    root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(".")
    d=load(root,"qpu-defect-performance.json")["rows"]
    s=load(root,"qpu-state-contracts.json")
    g=s["ghz"];bv=s["bv"]
    n=load(root,"qpu-nonclifford-review.json")["rows"]
    p=load(root,"qpu-application-review.json")["rows"]
    require(len({r["digest"] for r in d})==len(d)==646,"GHZ unique")
    require({r["digest"] for r in d}=={r["digest"] for r in g},"GHZ corpus alignment")
    require(len(g)==646 and all(r["ideal_same_state"]==r["complete_state_pass"] for r in g),"state agreement")
    changed=sum(not r["ideal_same_state"] for r in g)
    misses=sum(not r["ideal_same_state"] and r["single_transition_pass"] for r in g)
    require((changed,misses)==(458,168),"state counts")
    require(sum(r["verdict"]=="PASS" for r in d)==356,"single claim count")
    require(len({(r["bits"],r["secret"]) for r in bv})==len(bv)==60 and sum(r["detected_output_mutations"] for r in bv)==256,"BV")
    require(len(n)==864 and sum(r["verdict"]=="PASS" for r in n)==72,"structured T")
    require(len(p)==24 and len({r["task"] for r in p})==12 and all(r["verdict"]==r["oracle"] for r in p),"portfolio")
    require(sum(r["verdict"]=="PASS" for r in p)==12,"portfolio pass")
    out={"ghz_cases":646,"changed":changed,"single_misses":misses,"complete_misses":0,"bv_secrets":60,"bv_mutations":256,
        "structured_cases":864,"structured_pass":72,"portfolio_cases":24,"portfolio_intents":12,"physical_jobs":0,
        "scope":"recomputed counts from recorded rows; fresh producer/oracle runs are separate; no independent human review"}
    Path("quality-science.json").write_text(json.dumps(out,indent=2))
    print(json.dumps(out))
if __name__=="__main__":main()

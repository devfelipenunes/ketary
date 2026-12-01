"""Multi-claim repair workload and standalone authored scenario."""
import json,random,sys,itertools,ast,subprocess
from pathlib import Path
from qcontract import Circuit,Observable,ContractIR,state_eigen,verify,compile_checked,run_checked
from qcontract.portable_report import make_report,check_report
def main(out):
    root=Path(out);root.mkdir(exist_ok=True);rng=random.Random(2026120420);rows=[]
    for i in range(60):
        w=rng.randint(3,6);c=Circuit(w).h(0)
        for k in range(1,w):c.cx(0,k)
        a,b=rng.sample(range(w),2);c.x(a).z(b);bad=c.snapshot()
        labels=["X"*w]+["".join("Z" if j in (k,k+1) else "I" for j in reversed(range(w))) for k in range(w-1)]
        plan=ContractIR(w,tuple(state_eigen(f"s{j}",observable=Observable.from_label(lab)) for j,lab in enumerate(labels)))
        initial=[r.status for r in verify(bad,plan)]
        assert initial.count("FAIL")>=2
        candidates=[(g,k) for g in ("x","z") for k in range(w)]
        attempts=0;found=None;single=0
        for n in (1,2):
            for edits in itertools.combinations(candidates,n):
                attempts+=1;d=Circuit(w).extend(bad,wires=tuple(range(w)))
                for g,k in edits:getattr(d,g)(k)
                p=d.snapshot();checks=verify(p,plan)
                if all(r.status=="PASS" for r in checks):
                    raw=make_report(p,plan);assert check_report(p,plan,raw).status=="valid"
                    result=run_checked(compile_checked(p,plan),plan)
                    assert all(abs(result.expectation(Observable.from_label(lab))-1)<1e-9 for lab in labels)
                    found={"edits":edits,"digest":p.digest,"report_bytes":len(raw)}
                    if n==1:single+=1
                    if i<3:
                        folder=root/f"multi-syndrome-{i}";folder.mkdir(exist_ok=True)
                        (folder/"program.json").write_bytes(p.to_json());(folder/"contract.json").write_bytes(plan.to_json());(folder/"bad.json").write_bytes(bad.to_json());(folder/"evidence.json").write_bytes(raw)
                        (folder/"README.md").write_text("Multi-claim GHZ stabilizer verification and deterministic two-edit repair; no hardware, no agent.\n")
                    break
            if found:break
        rows.append({"id":i,"width":w,"initial":initial,"attempts":attempts,"single_edit_success":single,"accepted":found,"passed":found is not None})
    report={"schema":"qcontract.round3-repair/v1","cases":len(rows),"passed":sum(r["passed"] for r in rows),"attempts":sum(r["attempts"] for r in rows),"single_edit_success":sum(r["single_edit_success"] for r in rows),"rows":rows,"autonomous_agent_runs":0,"scope":"multi-claim generated state repair, fixed deterministic exhaustive search up to two distinct Pauli edits; not an autonomous model evaluation or usability study"}
    (root/"summary.json").write_text(json.dumps(report));print(json.dumps({k:v for k,v in report.items() if k!="rows"}));assert all(r["passed"] for r in rows)
if __name__=="__main__":main(sys.argv[1])

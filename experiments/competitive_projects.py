"""25 authored end-to-end scenario projects, shared test harness."""
import json,sys,hashlib
from pathlib import Path
from qcontract import Circuit,Observable,ContractIR,state_eigen,verify,compile_checked,run_checked,resources
from qcontract.portable_report import make_report,check_report
def main(out):
    out=Path(out);out.mkdir(exist_ok=True);rows=[]
    for w in range(2,7):
        for family in ("ghz","basis","graph","uncompute","phase"):
            c=Circuit(w);a=w//2
            if family=="ghz":
                c.h(0)
                for k in range(1,w):c.cx(0,k)
                label="X"*w;mut="z";wire=0
            elif family=="basis":
                for k in range(0,w,2):c.x(k)
                label=(" -" if a%2==0 else " ").strip()+"".join("Z" if k==a else "I" for k in reversed(range(w)));mut="x";wire=a
            elif family=="graph":
                for k in range(w):c.h(k)
                for k in range(w-1):c.h(k+1).cx(k,k+1).h(k+1)
                label="".join("X" if k==a else "Z" if abs(k-a)==1 else "I" for k in reversed(range(w)));mut="z";wire=a
            elif family=="uncompute":
                for k in range(w-1):c.cx(k,k+1)
                for k in reversed(range(w-1)):c.cx(k,k+1)
                label="".join("Z" if k==a else "I" for k in reversed(range(w)));mut="x";wire=a
            else:
                c.h(a).s(a)
                label="".join("Y" if k==a else "I" for k in reversed(range(w)));mut="z";wire=a
            # Freeze explicit property before additional implementation edits.
            plan=ContractIR(w,(state_eigen("required",observable=Observable.from_label(label)),))
            frozen=plan.digest
            c.x(0).x(0);p=c.snapshot()
            folder=out/f"{family}-{w}";folder.mkdir(exist_ok=True)
            raw=make_report(p,plan);assert check_report(p,plan,raw).status=="valid"
            assert verify(p,plan)[0].status=="PASS"
            artifact=compile_checked(p,plan)
            result=run_checked(artifact,plan)
            assert abs(result.expectation(Observable.from_label(label))-1)<1e-9
            getattr(c,mut)(wire);bad=c.snapshot();assert verify(bad,plan)[0].status=="FAIL"
            bad_report=make_report(bad,plan);assert check_report(bad,plan,bad_report).status=="valid"
            try:compile_checked(bad,plan)
            except ValueError:pass
            else:raise AssertionError("required bad claim accepted")
            assert plan.digest==frozen
            (folder/"contract.json").write_bytes(plan.to_json());(folder/"program.json").write_bytes(p.to_json());(folder/"mutant.json").write_bytes(bad.to_json())
            (folder/"evidence.json").write_bytes(raw);(folder/"mutant-evidence.json").write_bytes(bad_report)
            (folder/"README.md").write_text(f"# {family} ({w} wires)\nFrozen zero-input property: {label}.\nPositive circuit, compiled execution and single-gate mutant.\nUses shared canonical Python API harness; authored scenario, not a standalone external product.\n")
            rows.append({"project":folder.name,"label":label,"contract":frozen,"program":p.digest,"mutant":bad.digest,"source_gates":resources(p).gates,"compiled_gates":resources(artifact.program).gates,"controls":7,"passed":True})
    report={"schema":"qcontract.canonical-projects/v1","projects":len(rows),"passed":len(rows),"rows":rows,"scope":"25 authored small scenarios in five families; shared harness; not 25 independent production apps"}
    (out/"summary.json").write_text(json.dumps(report));print(json.dumps(report));assert len(rows)==25
if __name__=="__main__":main(sys.argv[1])

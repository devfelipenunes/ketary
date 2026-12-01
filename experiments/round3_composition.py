"""Remapped clean-subspace contracts, independent matrix check, adversarial evidence."""
import json,random,sys
from pathlib import Path
import numpy as np
from qcontract import Circuit,Observable,ContractIR,state_eigen,verify
from qcontract.domains import NamedDomain,CleanInput
from qcontract.models import canonical
from qcontract.portable_report import make_report,check_report
from qcontract.next_session import VerificationSession
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator
def main(out):
    rng=random.Random(2026120419);rows=[]
    for i in range(200):
        w=rng.randint(3,6);a,b,c=rng.sample(range(w),3)
        local=Circuit(3).h(0).cx(0,2).z(2).cx(0,2).cx(0,1).t(1).snapshot()
        p=Circuit(w).extend(local,wires=(a,b,c)).snapshot()
        q=QuantumCircuit(w);q.h(a);q.cx(a,c);q.z(c);q.cx(a,c);q.cx(a,b);q.t(b)
        plan=ContractIR(w,(NamedDomain("clean",CleanInput((c,))),))
        for bad in (False,True):
            source=Circuit(w).extend(p,wires=tuple(range(w)))
            circuit=q.copy()
            if bad:source.x(c);circuit.x(c)
            prog=source.snapshot();u=Operator(circuit).data
            inp=[k for k in range(1<<w) if not k&(1<<c)];outp=[k for k in range(1<<w) if k&(1<<c)]
            expected="PASS" if np.linalg.norm(u[np.ix_(outp,inp)])<1e-9 else "FAIL"
            assert expected==("FAIL" if bad else "PASS")
            got=verify(prog,plan,engine="native")[0].status
            rows.append({"id":f"clean:{i}:{int(bad)}","expected":expected,"observed":got,"passed":got==expected})
        builder=Circuit(w);before=builder.snapshot()
        try:builder.extend(local,wires=(a,a,c))
        except ValueError:pass
        else:raise AssertionError("aliased mapping admitted")
        assert builder.snapshot()==before
        # Remapped Clifford subset with two independent properties.
        p=Circuit(w).h(a).cx(a,b).snapshot()
        x="".join("X" if k in (a,b) else "I" for k in reversed(range(w)))
        z="".join("Z" if k in (a,b) else "I" for k in reversed(range(w)))
        plan=ContractIR(w,(state_eigen("x",observable=Observable.from_label(x)),state_eigen("z",observable=Observable.from_label(z))))
        session=VerificationSession();report=session.evaluate(p,plan,evidence=True)
        assert report.accepted and report.portable_evidence_complete
        raw=report.wide_evidence;assert check_report(p,plan,raw).status=="valid"
        variants=[]
        obj=json.loads(raw);obj["rows"].reverse();variants.append(canonical(obj))
        obj=json.loads(raw);obj["rows"][0]["evidence"]=obj["rows"][1]["evidence"];variants.append(canonical(obj))
        obj=json.loads(raw);obj["rows"][0]["status"]="FAIL";variants.append(canonical(obj))
        variants.append(raw[:-1]+b',"schema":"duplicate"}')
        statuses=[check_report(p,plan,v).status for v in variants]
        mutated=Circuit(w).extend(p,wires=tuple(range(w))).z(a).snapshot()
        cross=check_report(mutated,plan,raw).status
        quota=check_report(p,plan,raw,max_work=1).status
        assert statuses==["invalid"]*4 and cross=="invalid" and quota=="partial"
        session.clear();assert not session.evaluate(mutated,plan,evidence=True).accepted
        rows.append({"id":f"evidence:{i}","controls":6,"observed":statuses+[cross,quota],"passed":True})
    report={"schema":"qcontract.round3-composition/v1","cases":len(rows),"passed":sum(r["passed"] for r in rows),"rows":rows,"scope":"200 remappings with clean-subspace positive/negative and 200 adversarial report groups; matrix oracle tests all clean-input columns; no malicious in-process memory claims"}
    Path(out).write_text(json.dumps(report));print(json.dumps({k:v for k,v in report.items() if k!="rows"}));assert all(r["passed"] for r in rows)
if __name__=="__main__":main(sys.argv[1])

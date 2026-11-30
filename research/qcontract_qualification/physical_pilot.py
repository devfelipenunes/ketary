"""Offline pilot builder and strict count-analysis; never connects to IBM."""
import argparse,hashlib,json,math
from pathlib import Path
from qiskit import QuantumCircuit,transpile,qasm3
from qiskit.quantum_info import Statevector,Pauli
from qiskit.transpiler import CouplingMap

SHOTS=1024
ALPHA=.05/8
P0=.75
def upper(k):
    return math.fsum(math.exp(math.lgamma(SHOTS+1)-math.lgamma(i+1)-math.lgamma(SHOTS-i+1)+i*math.log(P0)+(SHOTS-i)*math.log1p(-P0)) for i in range(k,SHOTS+1))
def build():
    rows=[]
    for family,n in (("bell",2),("ghz",4)):
        for phase in (1,-1):
            for basis in ("ZZ","X"):
                cid=f"{family}_{'plus' if phase==1 else 'minus'}_{basis.lower()}"
                c=QuantumCircuit(n);c.h(0)
                for i in range(1,n):c.cx(0,i)
                if phase==-1:c.z(0)
                wires=[0,1] if basis=="ZZ" else list(range(n))
                label="".join(("Z" if basis=="ZZ" else "X") if i in wires else "I" for i in reversed(range(n)))
                expected=1 if basis=="ZZ" else phase
                assert abs(Statevector.from_instruction(c).expectation_value(Pauli(label)).real-expected)<1e-10
                if basis=="X":c.h(range(n))
                c.measure_all()
                yield cid,c,wires,expected
def plan(out):
    out.mkdir(parents=True,exist_ok=True);rows=[]
    for cid,c,wires,expected in build():
        raw=qasm3.dumps(c).encode("utf-8");(out/f"{cid}.qasm").write_bytes(raw)
        t=transpile(c,coupling_map=CouplingMap.from_line(c.num_qubits),
                    basis_gates=["rz","sx","x","cx"],seed_transpiler=17,optimization_level=1)
        rows.append(dict(id=cid,width=c.num_qubits,logical_wires=wires,expected_sign=expected,
                         shots=SHOTS,sha256=hashlib.sha256(raw).hexdigest(),synthetic_depth=t.depth(),
                         synthetic_ops=dict(t.count_ops())))
    assert len(rows)==8 and upper(803)<=ALPHA<upper(802)
    d=dict(status="offline-only",physical_jobs=0,proposed_shots=8*SHOTS,alpha_per_test=ALPHA,
           null_probability=P0,minimum_correct=803,circuits=rows,
           scope="Logical QASM, synthetic line transpilation only; actual target, calibration, layout, quota and authorization unresolved.")
    (out/"plan.json").write_text(json.dumps(d,indent=2))
    return d
def evaluate(plan,data):
    assert set(data)=={r["id"] for r in plan["circuits"]}
    results=[]
    for r in plan["circuits"]:
        counts=data[r["id"]];assert type(counts) is dict and counts
        n=r["width"];correct=0;total=0
        for key,value in counts.items():
            assert type(key) is str and len(key)==n and set(key)<={"0","1"}
            assert type(value) is int and value>=0
            total+=value
            parity=(-1)**sum(int(key[-1-i]) for i in r["logical_wires"])
            if parity==r["expected_sign"]:correct+=value
        assert total==SHOTS
        p=upper(correct)
        results.append(dict(id=r["id"],correct=correct,shots=total,pvalue=p,passes=p<=ALPHA))
    return dict(results=results,all_pass=all(x["passes"] for x in results))
def synthetic(plan,k):
    data={}
    for r in plan["circuits"]:
        n=r["width"];zero="0"*n;one="0"*(n-1)+"1"
        good,bad=(zero,one) if r["expected_sign"]==1 else (one,zero)
        data[r["id"]]={good:k,bad:SHOTS-k}
    return data
def main():
    ap=argparse.ArgumentParser();ap.add_argument("out",type=Path);a=ap.parse_args()
    p=plan(a.out)
    assert evaluate(p,synthetic(p,803))["all_pass"]
    assert not evaluate(p,synthetic(p,802))["all_pass"]
    ideal=evaluate(p,synthetic(p,1024));assert ideal["all_pass"]
    negative=0
    for mode in ("missing","extra","wrong_total","boolean","bad_key","negative"):
        d=synthetic(p,803);cid=p["circuits"][0]["id"]
        if mode=="missing":del d[cid]
        if mode=="extra":d["extra"]={}
        if mode=="wrong_total":d[cid]={"00":1023}
        if mode=="boolean":d[cid]={"00":True}
        if mode=="bad_key":d[cid]={"xx":1024}
        if mode=="negative":d[cid]={"00":1025,"01":-1}
        try:evaluate(p,d)
        except AssertionError:negative+=1
        else:raise AssertionError(mode)
    (a.out/"synthetic-checks.json").write_text(json.dumps(dict(status="passed",physical_jobs=0,
        ideal=ideal,threshold_controls=2,malformed_controls=negative),indent=2))
if __name__=="__main__":main()

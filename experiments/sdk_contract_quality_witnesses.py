"""E04 research-only signed commuting Pauli contract audit.

A complete rank test for pure-state Pauli eigenconditions, NOT arbitrary
contract satisfiability or a guarantee that an intended algorithm is captured.
"""
import json,random,sys
from pathlib import Path
import numpy as np
from qiskit.quantum_info import Pauli
from qcontract import ContractIR,Observable
from qcontract.contracts import Claim

def phase(o):return ((o.x&o.z).bit_count()+2*o.sign)%4
def multiply(a,b):
    x,z,p=a;u,v,q=b
    return (x^u,z^v,(p+q+2*((z&u).bit_count()%2))%4)
def audit(plan):
    if any(type(c) is not Claim or c.domain!="state-eigen" for c in plan.claims):return {"status":"UNSUPPORTED"}
    obs=[c.after for c in plan.claims];n=plan.width
    for i,a in enumerate(obs):
        for j,b in enumerate(obs[:i]):
            if ((a.x&b.z).bit_count()+(a.z&b.x).bit_count())%2:return {"status":"CONTRADICTORY","reason":"anticommuting","witness":[plan.claims[j].name,plan.claims[i].name]}
    basis={};redundant=[];dependencies=[]
    for c,a in zip(plan.claims,obs):
        v=(a.x,a.z,phase(a));witness={c.name}
        while v[0] or v[1]:
            mask=v[0]|(v[1]<<n);pivot=mask.bit_length()-1
            if pivot not in basis:
                basis[pivot]=(v,witness);break
            row,used=basis[pivot];v=multiply(v,row);witness=witness^used
        else:
            if v[2]==2:return {"status":"CONTRADICTORY","reason":"negative identity","witness":sorted(witness)}
            assert v[2]==0
            redundant.append(c.name);dependencies.append({'claim':c.name,'witness':sorted(witness)})
    rank=len(basis)
    assert rank<=n
    return {"status":"UNIQUE_STATE" if rank==n else "UNDERDETERMINED","rank":rank,"free_qubits":n-rank,"redundant":redundant,"dependencies":dependencies}

def label(o):
    return ("-" if o.sign else "+")+"".join("IXZY"[((o.x>>i)&1)+2*((o.z>>i)&1)] for i in reversed(range(o.width)))
def matrix_dimension(plan):
    n=plan.width;ident=np.eye(1<<n,dtype=complex)
    constraints=np.vstack([Pauli(label(c.after)).to_matrix()-ident for c in plan.claims])
    return int((1<<n)-np.linalg.matrix_rank(constraints,tol=1e-8))
def make(n,obs):
    return ContractIR.states(n,**{f"p{i}":o for i,o in enumerate(obs)})
def verify_witnesses(plan,result):
    """Independent Qiskit Pauli algebra, including signed products."""
    by_name={c.name:Pauli(label(c.after)) for c in plan.claims}
    ident=Pauli("I"*plan.width)
    def product(names):
        assert len(names)==len(set(names)) and all(k in by_name for k in names)
        value=ident
        for key in names:value=value.compose(by_name[key])
        return value
    if result["status"]=="CONTRADICTORY":
        keys=result["witness"]
        if result["reason"]=="anticommuting":
            assert len(keys)==2 and by_name[keys[0]].anticommutes(by_name[keys[1]])
        else:assert product(keys)==Pauli("-"+"I"*plan.width)
        return 1
    for entry in result["dependencies"]:
        assert entry["claim"] in entry["witness"]
        assert product(entry["witness"])==ident
    assert len(result["dependencies"])==len(result["redundant"])
    return len(result["dependencies"])

def from_pauli(p):
    return Observable.from_label(p.to_label())

def main():
    rows=[];rng=random.Random(819)
    for n in (2,3,4,8,16,64,128,1024):
        for seed in range(12):
            # Independent commuting graph stabilizer generators with random signs.
            count=min(n,24)
            gens=[]
            for i in range(count):
                axes=["I"]*n;axes[n-1-i]="X"
                for j in range(count):
                    if i!=j and ((i+j+seed)%5==0):axes[n-1-j]="Z"
                gens.append(Pauli(("-" if rng.randrange(2) else "")+"".join(axes)))
            assert all(a.commutes(b) for i,a in enumerate(gens) for b in gens[:i])
            extra=[]
            for _ in range(8):
                p=Pauli("I"*n)
                for g in rng.sample(gens,rng.randint(0,len(gens))):p=p.compose(g)
                extra.append(p)
            for kind in ("consistent","negative-dependency","anticommuting"):
                selected=gens+extra
                if kind=="negative-dependency":selected=selected+[-extra[-1]]
                elif kind=="anticommuting":
                    axes=["I"]*n;axes[-1]="Z";selected=selected+[Pauli("".join(axes))]
                obs=[from_pauli(p) for p in selected]
                plan=make(n,obs);result=audit(plan)
                checks=verify_witnesses(plan,result)
                if kind=="consistent":
                    assert result["rank"]==count and len(result["redundant"])==8
                else:assert result["status"]=="CONTRADICTORY"
                perm=list(obs);rng.shuffle(perm);other=make(n,perm);alt=audit(other)
                checks+=verify_witnesses(other,alt)
                assert alt["status"]==result["status"]
                if kind=="consistent":assert alt["rank"]==result["rank"]
                if n<=4:
                    expected=0 if kind!="consistent" else 1<<(n-count)
                    assert matrix_dimension(plan)==matrix_dimension(other)==expected
                rows.append({"width":n,"seed":seed,"kind":kind,"status":result["status"],"witness_checks":checks,"permutation_checked":True,"matrix_checked":n<=4})
    summary={"cases":len(rows),"permutations":len(rows),"witness_checks":sum(r["witness_checks"] for r in rows),"matrix_cases":sum(r["matrix_checked"] for r in rows),"max_width":1024}
    Path(sys.argv[1]).write_text(json.dumps({"scope":"research only, signed Pauli eigenconditions; Qiskit Pauli products independently verify dependency witnesses","summary":summary,"rows":rows},indent=2))
    print(json.dumps({"summary":summary}),flush=True)
if __name__=="__main__":main()

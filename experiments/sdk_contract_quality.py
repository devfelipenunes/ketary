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
    basis={};redundant=[]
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
            redundant.append(c.name)
    rank=len(basis)
    assert rank<=n
    return {"status":"UNIQUE_STATE" if rank==n else "UNDERDETERMINED","rank":rank,"free_qubits":n-rank,"redundant":redundant}

def label(o):
    return ("-" if o.sign else "+")+"".join("IXZY"[((o.x>>i)&1)+2*((o.z>>i)&1)] for i in reversed(range(o.width)))
def matrix_dimension(plan):
    n=plan.width;ident=np.eye(1<<n,dtype=complex)
    constraints=np.vstack([Pauli(label(c.after)).to_matrix()-ident for c in plan.claims])
    return int((1<<n)-np.linalg.matrix_rank(constraints,tol=1e-8))
def make(n,obs):
    return ContractIR.states(n,**{f"p{i}":o for i,o in enumerate(obs)})
def main():
    rows=[];rng=random.Random(701)
    for n in range(1,5):
        fixtures=[
          [Observable(n,0,0)],
          [Observable(n,0,0,1)],
          [Observable(n,1,0),Observable(n,0,1)],
          [Observable(n,0,1),Observable(n,0,1,1)],
          [Observable(n,0,1<<i) for i in range(n)],
          [Observable(n,0,1<<i) for i in range(n)]+[Observable(n,0,(1<<n)-1)],
        ]
        if n>=2:
            # XX * ZZ = -YY: phase-sensitive dependent contradiction.
            fixtures.extend([[Observable(n,3,0),Observable(n,0,3),Observable(n,3,3)], [Observable(n,3,0),Observable(n,0,3),Observable(n,3,3,1)]])
        for _ in range(100):
            count=rng.randint(1,2*n+3)
            fixtures.append([Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2)) for j in range(count)])
        for obs in fixtures:
            p=make(n,obs);a=audit(p);dim=matrix_dimension(p)
            expected=0 if a["status"]=="CONTRADICTORY" else 1<<a["free_qubits"]
            assert dim==expected,(n,obs,a,dim)
            rows.append({"width":n,"claims":len(obs),"matrix_dimension":dim,**a})
    # Wide rank controls with only 64 admitted claims (not all 1024 generators).
    for n in (64,128,1024):
        for count in (1,16,32,64):
            p=make(n,[Observable(n,0,1<<i) for i in range(count)])
            a=audit(p);assert a["rank"]==count and a["free_qubits"]==n-count
            rows.append({"width":n,"claims":count,**a})
    assert audit(ContractIR.transitions(1,map=("X","X")))["status"]=="UNSUPPORTED"
    summary={"cases":len(rows),"matrix_oracles":sum("matrix_dimension" in r for r in rows),"contradictory":sum(r["status"]=="CONTRADICTORY" for r in rows),"underdetermined":sum(r["status"]=="UNDERDETERMINED" for r in rows),"unique":sum(r["status"]=="UNIQUE_STATE" for r in rows),"cases_with_redundancy":sum(bool(r.get("redundant")) for r in rows)}
    Path(sys.argv[1]).write_text(json.dumps({"scope":"commuting signed Pauli state-eigen satisfiability and dimension; general transitions/equivalence unsupported; underdetermined may be intended; research prototype only","summary":summary,"rows":rows},indent=2))
    print(json.dumps({"summary":summary}))
if __name__=="__main__":main()

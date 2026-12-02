"""E01/E02: deterministic paired corpus, no SDK modification.
Independent analytic target states, Qiskit fidelity truth and matched
Pauli checks. Separate operator-level tests (all-input transitions).
"""
import json,math,random,sys,time
from pathlib import Path
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector,Pauli,Operator
from qcontract import ProgramIR,ContractIR,Observable,transition
from qcontract.models import Operation
from qcontract.sdk_workflow import bind
from qcontract.domains import NamedDomain,Equivalent,Reference

def op(g,*w):return Operation(g,tuple(w))
def circuit(n,ops):
    q=QuantumCircuit(n)
    for o in ops:getattr(q,o.gate)(*o.wires)
    return q
def label(n,terms,sign=0):
    axes=["I"]*n
    for i,a in terms.items():axes[n-1-i]=a
    return ("-" if sign else "")+"".join(axes)
def fixture(family,n,seed):
    rng=random.Random(seed);bits=rng.getrandbits(n);phase=bits&1
    target=np.zeros(1<<n,complex);props={}
    if family=="ghz":
        ops=[op("h",0)]+[op("cx",0,i) for i in range(1,n)]
        if phase:ops.append(op("z",0))
        target[0]=1/math.sqrt(2);target[-1]=(-1)**phase/math.sqrt(2)
        props["coherence"]=label(n,{i:"X" for i in range(n)},phase)
        for i in range(1,n):props["parity"+str(i)]=label(n,{0:"Z",i:"Z"})
    elif family=="graph":
        edges=[(i,i+1) for i in range(n-1)]+[(i,j) for i in range(n) for j in range(i+2,n) if rng.random()<.3]
        ops=[op("h",i) for i in range(n)]
        for a,b in edges:ops.extend([op("h",b),op("cx",a,b),op("h",b)])
        for i in range(n):
            terms={i:"X"}
            for a,b in edges:
                if i==a:terms[b]="Z"
                if i==b:terms[a]="Z"
            props["node"+str(i)]=label(n,terms)
        for x in range(1<<n):target[x]=(-1)**sum(((x>>a)&1)*((x>>b)&1) for a,b in edges)/math.sqrt(1<<n)
    elif family=="bv":
        anc=n-1;secret=bits&((1<<anc)-1)
        ops=[op("x",anc),op("h",anc)]+[op("h",i) for i in range(anc)]
        ops += [op("cx",i,anc) for i in range(anc) if secret>>i&1]+[op("h",i) for i in range(anc)]
        target[secret]=1/math.sqrt(2);target[secret+(1<<anc)]=-1/math.sqrt(2)
        props={f"bit{i}":label(n,{i:"Z"},secret>>i&1) for i in range(anc)}
        props["ancilla"]=label(n,{anc:"X"},1)
    else:
        # Independent Bell-pair registers and optional product ancilla.
        ops=[];target[0]=1
        for a in range(0,n-1,2):
            b=a+1;sgn=bits>>a&1;ops.extend([op("h",a),op("cx",a,b)])
            if sgn:ops.append(op("z",a))
            target=(target+(-1)**sgn*target[np.arange(1<<n)^((1<<a)|(1<<b))])/math.sqrt(2)
            props[f"pair{a}x"]=label(n,{a:"X",b:"X"},sgn)
            props[f"pair{a}z"]=label(n,{a:"Z",b:"Z"})
        if n%2:props["ancilla"]=label(n,{n-1:"Z"})
    # Seed-distinct identity padding, target remains fixed independently.
    for _ in range(3):
        g=rng.choice(["h","x","z"]);i=rng.randrange(n);pos=rng.randrange(len(ops)+1)
        ops[pos:pos]=[op(g,i),op(g,i)]
    # Identity at arbitrary point must preserve program; pads never count as defects.
    return tuple(ops),props,target

def mutants(n,ops,seed):
    rng=random.Random(seed+900);yield "original",ops
    for i in range(n):
        yield "phase-insert",ops+(op("z",i),)
        yield "bit-insert",ops+(op("x",i),)
        yield "equivalent-pair",ops+(op("h",i),op("h",i))
    for k in range(min(len(ops),12)):yield "delete",ops[:k]+ops[k+1:]
    for _ in range(24):
        k=rng.randrange(len(ops));i=rng.randrange(n)
        yield "replace",ops[:k]+(op(rng.choice(["h","x","z","s","sdg"]),i),)+ops[k+1:]
        k=rng.randrange(len(ops)+1);i,j=rng.sample(range(n),2)
        yield "insert-cx",ops[:k]+(op("cx",i,j),)+ops[k:]

def mutation():
    rows=[];seen=set();families=("ghz","graph","bv","bell-register")
    for family in families:
        for n in (3,4,6,8):
            for seed in (17,31,91,307,401,701):
                ops,props,target=fixture(family,n,seed)
                plan=ContractIR.states(n,**props);workflow=bind(plan)
                assert abs(abs(np.vdot(target,Statevector.from_instruction(circuit(n,ops)).data))**2-1)<1e-9
                accepted=0
                for kind,seq in mutants(n,ops,seed):
                    p=ProgramIR(n,seq);key=(plan.digest,p.digest)
                    if key in seen:continue
                    seen.add(key)
                    st=Statevector.from_instruction(circuit(n,seq));fidelity=float(abs(np.vdot(target,st.data))**2)
                    defective=abs(fidelity-1)>1e-9
                    report=workflow.verify(p)
                    assert report.portable_complete and workflow.replay(p,report.evidence).status=="valid"
                    matched=[abs(complex(st.expectation_value(Pauli(v)))-1)<1e-9 for v in props.values()]
                    assert tuple(r.verdict=="PASS" for r in report.rows)==tuple(matched)
                    assert report.accepted==all(matched)==(not defective),(family,n,seed,kind,fidelity)
                    weak=bool(max(abs(st.probabilities()-abs(target)**2))>1e-9)
                    rows.append({"family":family,"width":n,"seed":seed,"kind":kind,"program":p.digest,"contract":plan.digest,"defective":defective,"fidelity":fidelity,"qc":not report.accepted,"matched":not all(matched),"probabilities":weak})
                    accepted+=1
                    if accepted>=32:break
    assert len(rows)>=2000,len(rows)
    return rows

def transitions():
    rows=[]
    # All-input unitary oracle, not just the zero-input state.
    for n in (2,3,4,5):
        for seed in (17,31,91,307):
            rng=random.Random(seed)
            for family in ("clifford-network","structured-phase","residual-equivalence"):
                prefix=tuple(op(rng.choice(["h","s","x","z"]),rng.randrange(n)) for _ in range(5))
                suffix=tuple(op("cx",*rng.sample(range(n),2)) for _ in range(5))
                block=tuple(op("t",i) for i in range(n) for _ in range(2)) if family!="clifford-network" else (op("h",0),)
                p=ProgramIR(n,prefix+block+suffix);u=Operator(circuit(n,p.operations)).data
                if family=="residual-equivalence":
                    for mutant in (False,True):
                        ref=ProgramIR(n,prefix+tuple(op("s",i) if not(mutant and i==0) else op("sdg",i) for i in range(n))+suffix)
                        v=Operator(circuit(n,ref.operations)).data
                        want=abs(abs(np.trace(u.conj().T@v))/(1<<n)-1)<1e-9
                        plan=ContractIR(n,(NamedDomain("eq",Equivalent(Reference(n,ref.digest))),));w=bind(plan,references={ref.digest:ref})
                        r=w.verify(p);assert r.portable_complete and r.accepted==want
                        rows.append({"family":family,"width":n,"seed":seed,"expected":bool(want),"verdict":r.rows[0].verdict})
                else:
                    # Enumerate Paulis independently; correct input image from matrix trace.
                    import itertools
                    labels=["".join(a) for a in itertools.product("IXYZ",repeat=n)]
                    for _ in range(3):
                        after=rng.choice(labels);mat=u.conj().T@Pauli(after).to_matrix()@u
                        found=None
                        for before in labels:
                            pm=Pauli(before).to_matrix();coeff=np.trace(pm@mat)/(1<<n)
                            if abs(abs(coeff)-1)<1e-9:found=("-" if coeff.real<0 else "")+before;break
                        assert found is not None
                        for expected in (True,False):
                            before=found if expected else (found[1:] if found.startswith("-") else "-"+found)
                            plan=ContractIR(n,(transition("map",before=before,after=after),));w=bind(plan);r=w.verify(p)
                            assert r.portable_complete and r.accepted==expected
                            rows.append({"family":family,"width":n,"seed":seed,"expected":expected,"verdict":r.rows[0].verdict})
    return rows

def main():
    rows=mutation();maps=transitions()
    summary={"unique_program_contract_pairs":len(rows),"defective":sum(r["defective"] for r in rows),"correct_or_equivalent":sum(not r["defective"] for r in rows),"families":{},"all_input_checks":len(maps)}
    for family in sorted(set(r["family"] for r in rows)):summary["families"][family]=sum(r["family"]==family for r in rows)
    for k in ("qc","matched","probabilities"):
        summary[k]={"tp":sum(r[k] and r["defective"] for r in rows),"fp":sum(r[k] and not r["defective"] for r in rows),"fn":sum(not r[k] and r["defective"] for r in rows)}
    Path(sys.argv[1]).write_text(json.dumps({"summary":summary,"mutations":rows,"transitions":maps},indent=2))
    print(json.dumps({"summary":summary}),flush=True)
if __name__=="__main__":main()

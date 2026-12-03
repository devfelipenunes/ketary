"""Application pilot: offline contract-first Steane logical graph recovery.
No hardware, measurement, arbitrary quantum noise, fault-tolerant syndrome
extraction or general-purpose QEC claim. Exact static Clifford model only.
"""
import hashlib,json,random,sys,time
from pathlib import Path
from qcontract import Circuit,ContractIR,Observable,ProgramIR
from qcontract.sdk_workflow import bind
import stim
from qiskit import QuantumCircuit
from qiskit.quantum_info import Clifford,Pauli

# Hamming columns 1..7: unique nonzero 3-bit syndromes.
ROWS=tuple(tuple(j for j in range(7) if (j+1)>>i&1) for i in range(3))
PIVOTS=(0,1,3)
AXES=("X","Y","Z")

def edges(b):
    return tuple(sorted(set((i,i+1) for i in range(b-1))|set((i,i+2) for i in range(0,b-2,2))))

def intent(b):
    n=7*b;props={}
    for block in range(b):
        for axis in ("X","Z"):
            for i,row in enumerate(ROWS):
                mask=sum(1<<(7*block+j) for j in row)
                props[f"b{block}_{axis}{i}"]=Observable(n,mask if axis=="X" else 0,mask if axis=="Z" else 0)
    for i in range(b):
        x=127<<(7*i);z=0
        for a,c in edges(b):
            if a==i:z|=127<<(7*c)
            if c==i:z|=127<<(7*a)
        props[f"logical_graph_{i}"]=Observable(n,x,z)
    plan=ContractIR.states(n,**props)
    # Pure-state contract must have n independent commuting generators.
    obs=[c.after for c in plan.claims];basis={}
    for i,a in enumerate(obs):
        assert all(((a.x&c.z).bit_count()+(a.z&c.x).bit_count())%2==0 for c in obs[:i])
        v=a.x|(a.z<<n)
        while v:
            k=v.bit_length()-1
            if k not in basis:basis[k]=v;break
            v^=basis[k]
    assert len(basis)==n
    return plan

def prepare(b):
    c=Circuit(7*b)
    for block in range(b):
        off=block*7
        # Systematic dual-Hamming generator rows prepare |0_L>.
        for row,pivot in zip(ROWS,PIVOTS,strict=True):
            c.h(off+pivot)
            for j in row:
                if j!=pivot:c.cx(off+pivot,off+j)
        for j in range(7):c.h(off+j)
    # Transversal logical CZ = H target, CNOT, H target.
    for a,d in edges(b):
        for j in range(7):
            c.h(7*d+j).cx(7*a+j,7*d+j).h(7*d+j)
    return c.snapshot()

def append_errors(p,errors):
    c=Circuit.from_program(p)
    for wire,axis in errors:
        if axis in ("X","Y"):c.x(wire)
        if axis in ("Z","Y"):c.z(wire)
    return c.snapshot()

def decode(report,b):
    # For this known Pauli-error-on-stabilizer-state family only, FAIL is
    # the negative eigenvalue; NOT valid for arbitrary quantum states.
    if not report.portable_complete or any(r.verdict not in ("PASS","FAIL") for r in report.rows):
        raise ValueError("complete exact syndrome required")
    values={r.name:r.verdict=="FAIL" for r in report.rows};corrections=[]
    for block in range(b):
        for check,error in (("X","Z"),("Z","X")):
            syndrome=sum(int(values[f"b{block}_{check}{i}"])<<i for i in range(3))
            if syndrome:corrections.append((7*block+syndrome-1,error))
    return corrections

def label(o,reverse=False):
    order=range(o.width) if reverse else reversed(range(o.width))
    return ("-" if o.sign else "")+"".join("IXZY"[((o.x>>j)&1)+2*((o.z>>j)&1)] for j in order)

def stim_oracle(p,plan):
    c=stim.Circuit()
    c.append("I",[p.width-1])
    for o in p.operations:c.append(o.gate.upper(),list(o.wires))
    s=stim.TableauSimulator();s.do_circuit(c)
    return tuple("PASS" if s.peek_observable_expectation(stim.PauliString(label(claim.after,True)))==1 else "FAIL" for claim in plan.claims)

def qiskit_oracle(p,plan):
    q=QuantumCircuit(p.width)
    for o in p.operations:getattr(q,o.gate)(*o.wires)
    cl=Clifford(q)
    return tuple("PASS" if (lambda image:not any(image.x) and int(image.phase)==0)(Pauli(label(c.after)).evolve(cl,frame="h")) else "FAIL" for c in plan.claims)

def scenarios(b):
    yield "clean",(),True
    for w in range(7*b):
        for a in AXES:yield "single",((w,a),),True
    rng=random.Random(741+b)
    for _ in range(24):
        yield "cross-block",tuple((7*i+rng.randrange(7),rng.choice(AXES)) for i in range(b)),True
    for block in range(b):
        for a in ("X","Z"):
            for j in range(7):
                for k in range(j+1,7):
                    yield "same-block-double",((7*block+j,a),(7*block+k,a)),False
        yield "logical-Z",tuple((7*block+j,"Z") for j in range(7)),False
        yield "stabilizer-equivalent",tuple((7*block+j,"X") for j in ROWS[0]),True

def run(b,out):
    plan=intent(b);workflow=bind(plan);p=prepare(b);rows=[]
    assert workflow.verify(p).accepted
    folder=out.parent/f"logical-{b}";folder.mkdir(exist_ok=True)
    (folder/"contract.json").write_bytes(plan.to_json());(folder/"program.json").write_bytes(p.to_json())
    for index,(kind,errors,expected) in enumerate(scenarios(b)):
        faulty=append_errors(p,errors);t=time.perf_counter_ns();r=workflow.verify(faulty)
        before=tuple(x.verdict for x in r.rows)
        replay=workflow.replay(faulty,r.evidence)
        assert replay.status=="valid" and replay.verdicts==before
        correction=decode(r,b);fixed=append_errors(faulty,correction)
        rr=workflow.verify(fixed);replayed=workflow.replay(fixed,rr.evidence)
        after=tuple(x.verdict for x in rr.rows);elapsed=(time.perf_counter_ns()-t)/1e6
        assert replayed.status=="valid" and replayed.verdicts==after
        assert stim_oracle(faulty,plan)==before and stim_oracle(fixed,plan)==after
        # Cross-library oracle on deterministic representative subset.
        compare_qiskit=index%29==0 or kind in ("clean","logical-Z","stabilizer-equivalent")
        if compare_qiskit:
            assert qiskit_oracle(faulty,plan)==before and qiskit_oracle(fixed,plan)==after
        assert rr.accepted==expected,(b,kind,errors,correction)
        # Logical-only faults and double errors can pass code-space checks
        # after decoding; full logical graph state must still reject.
        if not expected:assert all(v=="PASS" for v in after[:6*b])
        if kind in ("clean","stabilizer-equivalent"):assert r.accepted and not correction
        if kind=="logical-Z":assert not correction and not r.accepted
        if kind=="single":assert not r.accepted and correction
        if index==0 or (kind not in {x["kind"] for x in rows}):
            for name,program,report in (("faulty",faulty,r),("recovered",fixed,rr)):
                (folder/f"{kind}-{name}-program.json").write_bytes(program.to_json())
                (folder/f"{kind}-{name}-evidence.json").write_bytes(report.evidence)
        rows.append({"blocks":b,"physical_qubits":7*b,"kind":kind,"errors":errors,"correction":correction,"expected_restored":expected,"restored":rr.accepted,"initial_accepted":r.accepted,"syndrome_clear_after":all(v=="PASS" for v in after[:6*b]),"qiskit_checked":compare_qiskit,"ms_full_workflow":elapsed,"before_evidence_sha256":hashlib.sha256(r.evidence).hexdigest(),"after_evidence_sha256":hashlib.sha256(rr.evidence).hexdigest()})
    # Evidence substitution is rejected even when the intended state is equal.
    good=workflow.verify(p)
    equivalent=append_errors(p,[(0,"X"),(0,"X")])
    assert not workflow.replay(equivalent,good.evidence).established
    return rows

def main():
    out=Path(sys.argv[1]);rows=[]
    for b in (2,4,8):
        batch=run(b,out);rows.extend(batch)
        print(json.dumps({"block_summary":{"blocks":b,"cases":len(batch),"restored":sum(r["restored"] for r in batch),"rejected":sum(not r["restored"] for r in batch),"qiskit_crosschecks":sum(r["qiskit_checked"] for r in batch)}}),flush=True)
    summary={"scenarios":len(rows),"restored":sum(r["restored"] for r in rows),"uncorrectable_rejected":sum(not r["restored"] for r in rows),"single_errors":sum(r["kind"]=="single" for r in rows),"cross_block":sum(r["kind"]=="cross-block" for r in rows),"qiskit_crosschecks":sum(r["qiskit_checked"] for r in rows),"stim_checks":2*len(rows),"portable_replays":2*len(rows),"max_physical_qubits":56}
    out.write_text(json.dumps({"scope":"offline ideal graph-state recovery from known Pauli-error family; exact symbolic syndrome, not physical measurement or fault-tolerant QEC; double errors tested X/X and Z/Z, not all multi-errors","summary":summary,"rows":rows},indent=2))
    print(json.dumps({"summary":summary}),flush=True)
if __name__=="__main__":main()

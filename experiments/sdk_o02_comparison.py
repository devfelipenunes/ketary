"""E03: matched signed Pauli transitions, setup and verification included.
No statevector straw man; compare exact tableau-based alternatives.
"""
import json,random,sys,time,statistics,hashlib,importlib.metadata as md
from pathlib import Path
import stim
from qiskit import QuantumCircuit
from qiskit.quantum_info import Clifford,Pauli
from qcontract import ProgramIR,ContractIR,Observable,transition
from qcontract.models import Operation
from qcontract.sdk_workflow import bind,SDKPolicy

def label(o):
    return ("-" if o.sign else "+")+"".join("IXZY"[((o.x>>i)&1)+2*((o.z>>i)&1)] for i in reversed(range(o.width)))
def from_stim(p,n):
    s=str(p)
    return Observable.from_label(("-" if s.startswith("-") else "")+s[1:][::-1].replace("_","I"))
def to_stim(o):
    return stim.PauliString(label(o)[0]+label(o)[1:][::-1])
def stim_p(p):
    c=stim.Circuit()
    c.append("I",[p.width-1])
    names={"h":"H","s":"S","sdg":"S_DAG","x":"X","z":"Z","cx":"CX"}
    for o in p.operations:c.append(names[o.gate],list(o.wires))
    return c.to_tableau().inverse()
def qiskit_p(p):
    q=QuantumCircuit(p.width)
    for o in p.operations:getattr(q,o.gate)(*o.wires)
    return Clifford(q)
def repeat(fn,n=3):
    values=[];res=None
    for _ in range(n):
        start=time.perf_counter_ns();res=fn();values.append(time.perf_counter_ns()-start)
    return res,{"median_ms":statistics.median(values)/1e6,"samples_ms":[v/1e6 for v in values]}
def case(n,k,seed,claim_count):
    rng=random.Random(seed)
    ops=[]
    for _ in range(k):
        g=rng.choice(("h","s","sdg","x","z","cx"));w=tuple(rng.sample(range(n),2 if g=="cx" else 1))
        ops.append(Operation(g,w))
    p=ProgramIR(n,tuple(ops))
    # Derive expectations via Stim once, outside measured trials.
    inv=stim_p(p);pairs=[]
    for i in range(claim_count):
        after=Observable(n,rng.getrandbits(n),rng.getrandbits(n),i%2)
        before=from_stim(inv(to_stim(after)),n)
        if i%4==3:before=Observable(n,before.x,before.z,before.sign^1)
        pairs.append((before,after))
    plan=ContractIR(n,tuple(transition(str(i),before=b,after=a) for i,(b,a) in enumerate(pairs)))
    expected=tuple(i%4!=3 for i in range(claim_count))
    def sdk(portable):
        r=bind(plan,policy=SDKPolicy(portable=portable)).verify(p)
        assert not portable or r.portable_complete
        return tuple(x.verdict=="PASS" for x in r.rows),len(r.evidence or b"")
    def stim_all():
        t=stim_p(p)
        return tuple(from_stim(t(to_stim(a)),n)==b for b,a in pairs)
    def qiskit_all():
        c=qiskit_p(p)
        return tuple(Pauli(label(a)).evolve(c,frame="h")==Pauli(label(b)) for b,a in pairs)
    # Repeat full cold path (build or admission included) on same immutable inputs.
    sd,st=repeat(lambda:sdk(False));po,pt=repeat(lambda:sdk(True));sr,sm=repeat(stim_all)
    assert sd[0]==po[0]==sr==expected,(n,k,claim_count)
    qtime=None
    if n<=256:
        qr,qtime=repeat(qiskit_all)
        assert qr==expected
    # Construct the same Stim circuit from one text buffer, not per-gate calls.
    def stim_text():
        names={'h':'H','s':'S','sdg':'S_DAG','x':'X','z':'Z','cx':'CX'}
        c=stim.Circuit('\n'.join([f'I {p.width-1}']+[names[o.gate]+' '+' '.join(map(str,o.wires)) for o in p.operations]))
        t=c.to_tableau().inverse()
        return tuple(from_stim(t(to_stim(a)),n)==b for b,a in pairs)
    fast,ft=repeat(stim_text);assert fast==expected
    # Warm tableau comparison isolates amortized query cost.
    warm,wm=repeat(lambda:tuple(from_stim(inv(to_stim(a)),n)==b for b,a in pairs))
    assert warm==expected
    return {"width":n,"gates":k,"claims":claim_count,"seed":seed,"logical_visits":k*claim_count,"verdicts":len(expected),"sdk":st,"sdk_portable":pt,"stim_cold":sm,"stim_warm":wm,"stim_text_cold":ft,"program_digest":p.digest,"contract_digest":plan.digest,"verdict_vector":list(expected),"qiskit_clifford_cold":qtime,"portable_bytes":po[1],"sdk_to_stim_cold_ratio":st["median_ms"]/sm["median_ms"]}
def main():
    rows=[]
    for n,k in ((16,256),(64,2048),(256,8192),(1024,32768),(1024,30000)):
        for count in ((64,) if k==30000 else (1,8,32)):
            r=case(n,k,71,count);rows.append(r);print(json.dumps({"row":r}),flush=True)
    summary={"cases":len(rows),"claims":sum(r["claims"] for r in rows),"max_width":1024,"max_gates":32768,"sdk_faster_than_stim_cold":sum(r["sdk_to_stim_cold_ratio"]<1 for r in rows),"qiskit_comparable_cases":sum(r["qiskit_clifford_cold"] is not None for r in rows)}
    Path(sys.argv[1]).write_text(json.dumps({"scope":"one runner, three repeats; cold includes API admission/conversion and full verdicts; Stim warm separate; portable additional assurance, not equivalent baseline; Qiskit capped at 256 by experiment design","summary":summary,"rows":rows},indent=2))
    print(json.dumps({"summary":summary}))
if __name__=="__main__":main()

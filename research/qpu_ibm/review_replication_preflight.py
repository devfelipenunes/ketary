"""Offline-only preregistration; no service, credentials or submit methods."""
import hashlib, io, json, random
from pathlib import Path
from qiskit import QuantumCircuit, qpy
from qiskit.quantum_info import Statevector
from qiskit.primitives import StatevectorSampler
from qiskit.providers.fake_provider import GenericBackendV2
from qiskit.transpiler import generate_preset_pass_manager
from qcontract import Circuit, ContractIR
from qcontract.sdk_workflow import bind
from qcontract.qiskit_adapter import to_qiskit
from pilot import measured, metrics

def require(c,msg):
    if not c:raise RuntimeError(msg)
def hash_qpy(q):
    b=io.BytesIO();qpy.dump(q,b);return hashlib.sha256(b.getvalue()).hexdigest()
def verify(n,source,claims,mutant):
    p=source.snapshot();flow=bind(ContractIR.states(n,**claims))
    r=flow.verify(p).require(portable=True)
    require(flow.replay(p,r.evidence).established,"Replay")
    require(not flow.verify(mutant.snapshot()).accepted,"Negative control")
    return to_qiskit(p),hashlib.sha256(r.evidence).hexdigest()
def ghz(n):
    c=Circuit(n).h(0);b=QuantumCircuit(n)
    b.h(0);claims={"global_x":"X"*n}
    for i in range(1,n):
        c.cx(0,i);b.cx(0,i);s=["I"]*n;s[-1]=s[-1-i]="Z";claims[f"zz{i}"]="".join(s)
    verified,ev=verify(n,c,claims,Circuit.from_program(c.snapshot()).z(0))
    return b,verified,ev
def bv():
    n=3;c=Circuit(n).x(2).h(2).h(0).h(1).cx(0,2).h(0).h(1)
    b=QuantumCircuit(n);b.x(2);b.h(2);b.h([0,1]);b.cx(0,2);b.h([0,1])
    q,ev=verify(n,c,{"bit0":"-IIZ","bit1":"IZI","ancilla":"-XII"},Circuit.from_program(c.snapshot()).x(0))
    return b,q,ev
def run():
    backend=GenericBackendV2(num_qubits=5,seed=42)
    pm=generate_preset_pass_manager(backend=backend,optimization_level=1,seed_transpiler=42)
    jobs=[]
    # 3 independent proposed Bell jobs; order counterbalanced and fixed.
    specs=[("Bell",2,i) for i in range(3)]+[("GHZ",3,0),("GHZ",5,0),("BV",3,0)]
    for ix,(family,n,rep) in enumerate(specs):
        b,q,ev=bv() if family=="BV" else ghz(n)
        require(b==q,"Logical mismatch")
        rows=[]
        bases=["Z","X"] if family!="BV" else ["Z"]
        for bi,basis in enumerate(bases):
            if family=="BV":
                circuits=[]
                for src in (b,q):
                    c=src.copy();c.measure_all();circuits.append(c)
                expected=Statevector.from_instruction(q).probabilities_dict()
            else:
                circuits=[measured(src,basis)[0] for src in (b,q)]
                expected=measured(q,basis)[1]
            a=pm.run(circuits)
            require(a[0]==a[1] and str(a[0].layout)==str(a[1].layout),"ISA mismatch")
            logical_hash=hash_qpy(circuits[0]);isa_hash=hash_qpy(a[0])
            order=[0,1] if (ix+bi)%2==0 else [1,0]
            for k in order:
                rows.append((circuits[k],expected,{"arm":("qiskit","qcontract")[k],"basis":basis,
                    "logical_qpy_sha256":logical_hash,"synthetic_isa_qpy_sha256":isa_hash,
                    "layout":str(a[k].layout),"depth":a[k].depth(),"evidence_sha256":ev if k else None}))
        result=StatevectorSampler(seed=42+ix).run([r[0] for r in rows],shots=128).result()
        out=[]
        for (_,expected,row),pub in zip(rows,result,strict=True):
            counts=pub.data.meas.get_counts()
            if family=="BV":
                require(sum(counts.values())==128 and all(k[-2:]=="01" for k in counts),"BV output")
                row["counts"]=counts
            else:
                m=metrics(counts,expected,n,row["basis"],128)
                require(all(abs(x-1)<1e-10 for x in m["stabilizers"].values()),"Ideal stabilizer")
                row.update(m)
            out.append(row)
        jobs.append({"family":family,"width":n,"replicate":rep,"seed":42+ix,
                     "proposed_shots":128*len(out),"rows":out,"physical_calibration":None})
    data={"mode":"offline_only","physical_jobs":0,"proposed_jobs":len(jobs),"proposed_total_shots":sum(j["proposed_shots"] for j in jobs),
          "jobs":jobs,"stop_conditions":["confirmed current quota and separate explicit physical budget","confirmed key rotation","backend operational and calibration snapshot available","all required contracts and replay pass","no automatic retries; retain job IDs and usage receipts"],
          "limitations":"Synthetic topology and ideal sampler only. Synthetic QPY hashes are artifact identifiers, not future hardware ISA identity. Recompile and capture actual calibration per authorized job. No estimate of billed seconds from shots. Bell independent job units; GHZ/BV exploratory."}
    Path("qpu-replication-preflight.json").write_text(json.dumps(data,indent=2))
    print({k:data[k] for k in ("mode","physical_jobs","proposed_jobs","proposed_total_shots")})
if __name__=="__main__":run()

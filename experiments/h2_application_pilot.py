"""End-to-end ideal H2 chemistry pilot, not production deployment or hardware.

Generate the electronic Hamiltonian from PySCF integrals, check the reduced
paired determinant sector against full FCI, then optimize identical discrete
ansatz families using both SDKs. Qiskit continuous Ry is a separate capability
comparison. QContract numerical execution is NOT checked compile/run for T.
"""
import hashlib, importlib.metadata as md, json, math, statistics, sys, time, tokenize, io
from pathlib import Path
import numpy as np
from scipy.optimize import minimize_scalar
from pyscf import gto, scf, ao2mo, fci
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector, SparsePauliOp
from qcontract import Circuit, ContractIR, Observable, verify
from qcontract.execution_policy import execute, ExecutionPolicy
from qcontract.next_session import VerificationSession

GATES=("h","s","sdg","t","tdg","x","z")
DEPTH=18;BEAM=16;TOL=1.6e-3
LABELS=("II","IZ","XX")
POLICY=ExecutionPolicy(backend="sparse",max_work=10000,max_support=4)
PARITY=ContractIR.states(2,paired="ZZ")
def need(ok,msg):
    if not ok:raise RuntimeError(msg)

def chemistry(distance):
    mol=gto.M(atom=f"H 0 0 0; H 0 0 {distance}",basis="sto-3g",unit="Angstrom",charge=0,spin=0,verbose=0)
    mf=scf.RHF(mol);mf.conv_tol=1e-12;mf.kernel()
    need(mf.converged,"RHF convergence")
    mo=mf.mo_coeff;n=mo.shape[1];need(n==2,"minimal-basis orbital count")
    h=mo.T@mf.get_hcore()@mo;eri=ao2mo.kernel(mol,mo)
    solver=fci.direct_spin1.FCI(mol);solver.conv_tol=1e-12
    total,ci=solver.kernel(h,eri,n,(1,1),ecore=mol.energy_nuc())
    absorbed=fci.direct_spin1.absorb_h1e(h,eri,n,(1,1),.5)
    eye=np.eye(4)
    full=np.column_stack([fci.direct_spin1.contract_2e(absorbed,e.reshape(2,2),n,(1,1)).ravel() for e in eye])
    full+=np.eye(4)*mol.energy_nuc()
    need(np.max(abs(full-full.T))<1e-10,"Hamiltonian symmetry")
    pair=full[np.ix_([0,3],[0,3])]
    need(np.max(abs(full[np.ix_([0,3],[1,2])]))<1e-9,"pair sector not invariant")
    eig=float(np.linalg.eigvalsh(pair)[0])
    need(abs(eig-total)<1e-9 and abs(float(np.linalg.eigvalsh(full)[0])-total)<1e-9,"reduced sector vs full FCI")
    coeff=[float(np.trace(pair)/2),float((pair[0,0]-pair[1,1])/2),float(pair[0,1])]
    return dict(distance_angstrom=distance,nuclear_repulsion_ha=float(mol.energy_nuc()),rhf_total_ha=float(mf.e_tot),fci_total_ha=float(total),pair_matrix_ha=pair.tolist(),coefficients_ha=dict(zip(LABELS,coeff)))

QISKIT_SOURCE="""def energy_qiskit(word, coeff, defect=None):
    circuit = QuantumCircuit(2)
    for gate in word:
        getattr(circuit, gate)(0)
    circuit.cx(0, 1)
    if defect:
        getattr(circuit, defect)(0)
    state = Statevector.from_instruction(circuit)
    terms = tuple(float(state.expectation_value(op).real) for op in QISKIT_OPS)
    fingerprint = terms[1:] + (float(state.expectation_value(QISKIT_Y).real),)
    return float(sum(a*b for a,b in zip(coeff,terms))), fingerprint, float(state.expectation_value(QISKIT_ZZ).real)
"""
QCONTRACT_SOURCE="""def energy_qcontract(word, coeff, defect=None):
    circuit = Circuit(2)
    for gate in word:
        circuit.append(gate, 0)
    circuit.cx(0, 1)
    if defect:
        circuit.append(defect, 0)
    program = circuit.snapshot()
    state, usage = execute(program, POLICY)
    terms = tuple(state.expectation(op) for op in QC_OPS)
    fingerprint = terms[1:] + (state.expectation(QC_Y),)
    return float(sum(a*b for a,b in zip(coeff,terms))), fingerprint, state.expectation(QC_ZZ)
"""
QISKIT_OPS=tuple(SparsePauliOp.from_list([(x,1.)]) for x in LABELS)
QISKIT_Y=SparsePauliOp.from_list([("XY",1.)]);QISKIT_ZZ=SparsePauliOp.from_list([("ZZ",1.)])
QC_OPS=tuple(Observable.from_label(x) for x in LABELS)
QC_Y=Observable.from_label("XY");QC_ZZ=Observable.from_label("ZZ")
exec(QISKIT_SOURCE);exec(QCONTRACT_SOURCE)

def continuous(coeff):
    op=SparsePauliOp.from_list(list(zip(LABELS,coeff)))
    def energy(theta):
        c=QuantumCircuit(2);c.ry(theta,0);c.cx(0,1)
        return float(Statevector.from_instruction(c).expectation_value(op).real)
    start=time.perf_counter_ns()
    res=minimize_scalar(energy,bounds=(-math.pi,math.pi),method="bounded",options={"xatol":1e-11})
    need(res.success,"continuous optimizer")
    return dict(energy_ha=float(res.fun),theta=float(res.x),evaluations=int(res.nfev),elapsed_ns=time.perf_counter_ns()-start)

def optimize(score,coeff):
    # Same deterministic finite beam search and energy tolerance, separately
    # executed in each SDK. Fingerprints deduplicate global-phase equivalents.
    start=time.perf_counter_ns();seen=set();log=[];beam=[()];best=None
    def evaluate(word):
        nonlocal best
        energy,fp,parity=score(word,coeff)
        need(abs(parity-1)<1e-10,"ansatz parity")
        key=tuple(round(float(x),10) for x in fp)
        log.append((word,energy,key))
        row=(round(energy,10),len(word),word,energy)
        if best is None or row[:3]<best[:3]:best=row
        return key,row
    key,_=evaluate(());seen.add(key)
    for _ in range(DEPTH):
        pool=[]
        for word in beam:
            for gate in GATES:
                child=word+(gate,)
                key,row=evaluate(child)
                if key not in seen:seen.add(key);pool.append(row)
        if not pool:break
        pool.sort(key=lambda r:r[:3]);beam=[row[2] for row in pool[:BEAM]]
    return dict(word=list(best[2]),energy_ha=best[3],evaluations=len(log),unique_states=len(seen),elapsed_ns=time.perf_counter_ns()-start,trace=log)

def program(word,defect=None):
    c=Circuit(2)
    for g in word:c.append(g,0)
    c.cx(0,1)
    if defect:c.append(defect,0)
    return c.snapshot()

def verify_probe(word):
    session=VerificationSession(allow_native=True)
    p=program(word);bad=program(word,"x")
    out=[]
    for variant,c,expected in (("correct",p,"PASS"),("parity_mutant",bad,"FAIL")):
        report=session.evaluate(c,PARITY,engine="native",evidence=True)
        status=report.rows[0].verdict
        need(status not in ("PASS","FAIL") or status==expected,"wrong native parity verdict")
        strict=VerificationSession().bind(PARITY).verify(c)
        out.append(dict(variant=variant,expected=expected,native_verdict=status,native_route=report.rows[0].route,native_reason=report.rows[0].reason,native_portable_complete=report.portable_evidence_complete,strict_status=strict.rows[0].verdict,strict_accepted=strict.accepted,strict_portable_complete=strict.portable_evidence_complete))
    return out

def evaluate_geometry(distance):
    row=chemistry(distance);coeff=list(row["coefficients_ha"].values());exact=row["fci_total_ha"]
    continuous_result=continuous(coeff)
    need(abs(continuous_result["energy_ha"]-exact)<1e-8,"continuous VQE vs FCI")
    a=optimize(energy_qiskit,coeff);b=optimize(energy_qcontract,coeff)
    # Independently authored execution routes on all candidates from both
    # searches, even if numerical tie handling yields different paths.
    words=sorted({tuple(v[0]) for v in a["trace"]+b["trace"]},key=lambda x:(len(x),x))
    deltas=[]
    for word in words:
        x=energy_qiskit(word,coeff);y=energy_qcontract(word,coeff)
        deltas.append(abs(x[0]-y[0]))
        need(max(abs(u-v) for u,v in zip(x[1],y[1]))<1e-9 and abs(x[2]-y[2])<1e-9,"observable drift")
    need(max(deltas)<1e-9,"energy drift")
    for r in (a,b,continuous_result):
        r["error_ha"]=r["energy_ha"]-exact
        need(r["error_ha"]>=-1e-8,"violates variational bound")
        r["chemical_accuracy"]=abs(r["error_ha"])<=TOL
    word=b["word"];mutant={}
    for gate in ("x","z"):
        x=energy_qiskit(word,coeff,gate);y=energy_qcontract(word,coeff,gate)
        need(abs(x[0]-y[0])<1e-9 and abs(x[2]-y[2])<1e-9,"mutant parity")
        mutant[gate]=dict(energy_ha=y[0],parity=y[2],error_ha=y[0]-exact)
    need(abs(mutant["x"]["parity"]+1)<1e-9 and abs(mutant["z"]["parity"]-1)<1e-9,"mutant parity scope")
    return {**row,"qiskit_continuous":continuous_result,"qiskit_discrete":a,"qcontract_discrete":b,"matched_unique_words":len(words),"max_abs_energy_delta_ha":max(deltas),"mutants":mutant,"verification":verify_probe(word)}

def count(code):
    excluded={tokenize.COMMENT,tokenize.NL,tokenize.NEWLINE,tokenize.INDENT,tokenize.DEDENT,tokenize.ENDMARKER}
    return dict(tokens=sum(t.type not in excluded for t in tokenize.generate_tokens(io.StringIO(code).readline)),lines=len(code.splitlines()),characters=len(code),source=code)

def main():
    rows=[evaluate_geometry(d) for d in (.50,.735,1.50)]
    nonclifford=verify_probe(("h","t"))
    need(all(r["strict_status"]=="UNSUPPORTED" and not r["strict_accepted"] for r in nonclifford),"non-Clifford lifecycle wrongly accepted")
    result=dict(schema="qcontract.h2-application-pilot/v1",scope="ideal CPU simulation; reduced H2 minimal basis, not production deployment, hardware, general chemistry or human/agent productivity",versions={x:md.version(x) for x in ("pyscf","qiskit","numpy","scipy","qcontract-p02-core-local","qcontract-p02-native-local","qcontract-native-alpha-local")},settings=dict(depth=DEPTH,beam=BEAM,chemical_accuracy_ha=TOL,labels=LABELS),rows=rows,nonclifford_probe=nonclifford,authored_kernel_metrics={"qiskit":count(QISKIT_SOURCE),"qcontract":count(QCONTRACT_SOURCE)},limitations=["QContract lacks parameterized Ry and integrated chemistry frontend","QContract discrete T execution is bounded numerical execution, not checked lifecycle","parity is necessary for the chosen encoded sector, not sufficient for ground energy","kernel counts exclude shared driver/imports/setup, not full productivity","no external agent trials"])
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(dict(geometries=[{k:r[k] for k in ("distance_angstrom","fci_total_ha","matched_unique_words","max_abs_energy_delta_ha","mutants","verification")}|{arm:{k:v for k,v in r[arm].items() if k!="trace"} for arm in ("qiskit_continuous","qiskit_discrete","qcontract_discrete")} for r in rows],nonclifford_probe=nonclifford,source_tokens={k:v["tokens"] for k,v in result["authored_kernel_metrics"].items()})))
if __name__=="__main__":main()

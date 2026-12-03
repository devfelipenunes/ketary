"""Same signed-image task and separate phase-insensitive equivalence task.
No certificate-vs-image performance claim."""
import random,statistics,time,json,pathlib,sys,importlib.metadata as md
import stim
from mqt import qcec
from qiskit import QuantumCircuit
from qiskit.quantum_info import Clifford,Pauli,PauliList
from qcontract.models import ProgramIR,Operation,Observable
from qcontract.wide_clifford import image
from qcontract.portable_clifford import _table_replay_admitted
G=("h","s","sdg","x","z","cx")
N={"h":"H","s":"S","sdg":"S_DAG","x":"X","z":"Z","cx":"CX"}
def make(n,d,rng):
    return ProgramIR(n,tuple(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))) for g in (rng.choice(G) for _ in range(d))))
def qc(p):
    c=QuantumCircuit(p.width)
    for op in p.operations:getattr(c,op.gate)(*op.wires)
    return c
def sc(p):
    c=stim.Circuit();c.append("I",[p.width-1])
    for op in p.operations:c.append(N[op.gate],list(op.wires))
    return c
def qlabel(o):return ("-" if o.sign else "")+"".join("IZXY"[2*(o.x>>i&1)+(o.z>>i&1)] for i in reversed(range(o.width)))
def slabel(o):return ("-" if o.sign else "+")+"".join("IXZY"[(o.x>>i&1)+2*(o.z>>i&1)] for i in range(o.width))
def from_stim(p,n):
    assert p.sign in (1,-1)
    return Observable(n,sum(1<<i for i in range(n) if p[i] in (1,2)),sum(1<<i for i in range(n) if p[i] in (2,3)),int(p.sign==-1))
def timing(routes,rng,reps=5):
    samples={k:[] for k in routes}
    for f in routes.values():f()
    for _ in range(reps):
        order=list(routes);rng.shuffle(order)
        for k in order:
            t=time.perf_counter_ns();routes[k]();samples[k].append(time.perf_counter_ns()-t)
    return {"samples_ns":samples,"median_ns":{k:statistics.median(v) for k,v in samples.items()}}
def classify(r):
    v=str(getattr(r,"name",r)).split(".")[-1].lower()
    if v in ("equivalent","equivalent_up_to_global_phase"):return "PASS"
    if v=="not_equivalent":return "FAIL"
    return "INCONCLUSIVE"
def equivalent(a,b):
    for i in range(a.width):
        for x,z in ((1<<i,0),(0,1<<i)):
            o=Observable(a.width,x,z)
            if image(a,o).image!=image(b,o).image:return "FAIL"
    return "PASS"
def main():
    rng=random.Random(81109);rows=[];eq=[]
    for n,d in ((8,100),(64,1000),(256,1000),(1024,4096)):
        p=make(n,d,rng);q=qc(p);s=sc(p)
        cl=Clifford(q);tb=stim.Tableau.from_circuit(s).inverse()
        prep=timing({"qiskit":lambda:Clifford(q),"stim":lambda:stim.Tableau.from_circuit(s).inverse()},rng,3)
        for count in (1,10,64):
            obs=tuple(Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2)) for _ in range(count))
            qp=tuple(Pauli(qlabel(o)) for o in obs);sp=tuple(stim.PauliString(slabel(o)) for o in obs)
            def ours():return _table_replay_admitted(p,obs)
            qpl=PauliList([qlabel(o) for o in obs])
            def qiskit():return tuple(Observable.from_label(o.evolve(cl,frame="h").to_label()) for o in qp)
            def vectorized():
                result=qpl.evolve(cl,frame="h")
                return tuple(Observable.from_label(o.to_label()) for o in result)
            def qiskit_e2e():
                result=qpl.evolve(Clifford(q),frame="h")
                return tuple(Observable.from_label(o.to_label()) for o in result)
            def stim_e2e():
                table=stim.Tableau.from_circuit(s).inverse()
                return tuple(from_stim(table(o),n) for o in sp)
            def stim_query():return tuple(from_stim(tb(o),n) for o in sp)
            assert ours()==qiskit()==vectorized()==stim_query()==qiskit_e2e()==stim_e2e()
            rows.append({"width":n,"gates":d,"claims":count,"prepared_input_conversion_excluded":True,"setup":prep,"timing":timing({"qcontract":ours,"qiskit_scalar":qiskit,"qiskit_vectorized":vectorized,"stim":stim_query,"qiskit_with_setup":qiskit_e2e,"stim_with_setup":stim_e2e},rng)})
    for n in (2,4,8,16):
        a=make(n,4*n,rng)
        for gates,want in ((("s","sdg"),"PASS"),(("x","z","x","z"),"PASS"),(("x",),"FAIL")):
            b=a.then(ProgramIR(n,tuple(Operation(g,(0,)) for g in gates)));qa,qb=qc(a),qc(b)
            def external():return classify(qcec.verify(qa,qb,method="alternating",timeout=5).equivalence)
            assert equivalent(a,b)==want
            got=external();assert got in (want,"INCONCLUSIVE")
            eq.append({"width":n,"expected":want,"qcec":got,"timing":timing({"qcontract":lambda:equivalent(a,b),"qcec":external},rng,3)})
    assert any(x["qcec"]=="PASS" for x in eq) and any(x["qcec"]=="FAIL" for x in eq)
    pathlib.Path(sys.argv[1]).write_text(json.dumps({"scope":"signed Hermitian Pauli outputs in same typed form; preparation separate; QCEC phase-insensitive Clifford equivalence with distinct tolerance, inconclusive retained; shared CI","versions":{k:md.version(k) for k in ("stim","qiskit","mqt.qcec")},"images":rows,"equivalence":eq},indent=2)+"\n")
if __name__=="__main__":main()

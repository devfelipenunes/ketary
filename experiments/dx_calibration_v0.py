"""Authored paired DX calibration; no human or agent productivity claim.

Compare exact Clifford properties, not deliberately weak histogram tests.
Count complete standalone route source (imports, specification and implementation).
Fixtures and expected outcomes are frozen here, separately from the solutions.
"""
import ast, hashlib, importlib.metadata as md, io, json, random, statistics, sys, time, tokenize
from pathlib import Path
from qiskit import QuantumCircuit
from qiskit.quantum_info import Clifford
import stim
import qcontract as q

P="PASS"; F="FAIL"
BELL=[("h",(0,)),("cx",(0,1))]
GHZ=[("h",(0,))]+[("cx",(0,i)) for i in (1,2,3)]
ID=[("h",(0,)),("s",(1,)),("cx",(0,1)),("cx",(0,1)),("sdg",(1,)),("h",(0,))]
TASKS=(
    ("bell",2,"state",("XX","ZZ"),BELL,(
        ("correct",[],(P,P)),("phase",[("z",(0,))],(F,P)),("bit",[("x",(0,))],(P,F)),("equivalent",[("h",(1,)),("h",(1,))],(P,P)))),
    ("ghz",4,"state",("XXXX","IIZZ","IZIZ","ZIIZ"),GHZ,(
        ("correct",[],(P,P,P,P)),("phase",[("z",(3,))],(F,P,P,P)),("bit",[("x",(2,))],(P,P,F,P)),("equivalent",[("s",(0,)),("sdg",(0,))],(P,P,P,P)))),
    ("signed-wire-order",2,"state",("-IZ","ZI"),[("x",(0,))],(
        ("correct",[],(P,P)),("wrong-sign",[("x",(0,))],(F,P)),("wrong-wire",[("x",(1,))],(P,F)),("equivalent",[("h",(1,)),("h",(1,))],(P,P)))),
    ("cnot-transition",2,"transition",(("XX","IX"),("ZZ","ZI")),[("cx",(0,1))],(
        ("correct",[],(P,P)),("removed-gate",[("cx",(0,1))],(F,F)),("phase",[("z",(0,))],(F,P)),("equivalent",[("s",(1,)),("sdg",(1,))],(P,P)))),
    ("composed-inverse",2,"transition",tuple((x,x) for x in ("IX","IZ","XI","ZI")),ID,(
        ("correct",[],(P,P,P,P)),("phase",[("z",(0,))],(F,P,P,P)),("bit",[("x",(1,))],(P,P,P,F)),("equivalent",[("s",(0,)),("sdg",(0,))],(P,P,P,P)))),
)
NAMES={"h":"H","s":"S","sdg":"S_DAG","x":"X","z":"Z","cx":"CX"}

def require(ok,msg):
    if not ok:raise RuntimeError(msg)

def sources(width,kind,spec,compose=False):
    # Both implementations use the same neutral gate list. Neither sees expected verdicts.
    if kind=="state":
        qc_spec=f"intent = ContractIR({width}, tuple(state_eigen(x, observable=Observable.from_label(x)) for x in {spec!r}))"
        qi_spec=f"intent = tuple(Pauli(x) for x in {spec!r})"
        qi_check="""    images = (p.evolve(tableau, frame="h") for p in intent)
    return tuple("PASS" if not any(p.x) and int(p.phase)==0 else "FAIL" for p in images)"""
    else:
        qc_spec=f"intent = ContractIR({width}, tuple(transition(str(i), before=Observable.from_label(a), after=Observable.from_label(b)) for i,(a,b) in enumerate({spec!r})))"
        qi_spec=f"intent = tuple((Pauli(a),Pauli(b)) for a,b in {spec!r})"
        qi_check="""    return tuple("PASS" if b.evolve(tableau, frame="h")==a else "FAIL" for a,b in intent)"""
    # Compose and adjoint on the actual paired authoring task; no hand-expanded inverse in solutions.
    qc_build=(
        f"""    circuit = Circuit({width})
    for gate,wires in ops[:3]:
        circuit.append(gate,*wires)
    module = circuit.snapshot()
    program = module.then(module.adjoint())
    tail = Circuit({width})
    for gate,wires in ops[6:]:
        tail.append(gate,*wires)
    program = program.then(tail.snapshot())""" if compose else
        f"""    circuit = Circuit({width})
    for gate,wires in ops:
        circuit.append(gate,*wires)
    program = circuit.snapshot()""")
    qi_build=(
        f"""    module = QuantumCircuit({width})
    for gate,wires in ops[:3]:
        getattr(module,gate)(*wires)
    circuit = module.compose(module.inverse())
    for gate,wires in ops[6:]:
        getattr(circuit,gate)(*wires)""" if compose else
        f"""    circuit = QuantumCircuit({width})
    for gate,wires in ops:
        getattr(circuit,gate)(*wires)""")
    qc_import="state_eigen" if kind=="state" else "transition"
    return {
        "qcontract":f"""from qcontract import Circuit, ContractIR, Observable, {qc_import}, verify
{qc_spec}
def evaluate(ops):
{qc_build}
    return tuple(r.status for r in verify(program,intent))
""",
        "qiskit":f"""from qiskit import QuantumCircuit
from qiskit.quantum_info import Clifford, Pauli
{qi_spec}
def evaluate(ops):
{qi_build}
    tableau = Clifford(circuit)
{qi_check}
"""}

def count(source):
    tree=ast.parse(source)
    tokens=[x for x in tokenize.generate_tokens(io.StringIO(source).readline) if x.type not in
        (tokenize.COMMENT,tokenize.NL,tokenize.NEWLINE,tokenize.INDENT,tokenize.DEDENT,tokenize.ENDMARKER)]
    return {"lines":sum(bool(x.strip()) and not x.lstrip().startswith("#") for x in source.splitlines()),
            "characters":len(source),"tokens":len(tokens),"statements":sum(isinstance(n,ast.stmt) for n in ast.walk(tree)),
            "sha256":hashlib.sha256(source.encode()).hexdigest()}

def independent(width,kind,spec,ops):
    c=stim.Circuit();c.append("I",[width-1])
    for g,w in ops:c.append(NAMES[g],list(w))
    tab=stim.Tableau.from_circuit(c).inverse()
    def pauli(label):
        sign="-" if label.startswith("-") else "+"
        return stim.PauliString(sign+label.lstrip("-")[::-1])
    if kind=="state":
        images=[tab(pauli(x)) for x in spec]
        return tuple(P if p.sign==1 and all(p[i] in (0,3) for i in range(width)) else F for p in images)
    return tuple(P if tab(pauli(b))==pauli(a) else F for a,b in spec)

def paired(out):
    rows=[]
    for task,width,kind,spec,base,variants in TASKS:
        src=sources(width,kind,spec,compose=task=="composed-inverse")
        funcs={}
        for arm,source in src.items():
            folder=out/"solutions"/task;folder.mkdir(parents=True,exist_ok=True)
            (folder/(arm+".py")).write_text(source,encoding="utf-8")
            space={};exec(compile(source,arm+".py","exec"),space)
            funcs[arm]=space["evaluate"]
        cases=[]
        for variant,tail,want in variants:
            ops=base+tail
            require(independent(width,kind,spec,ops)==want,task+" independent fixture disagreement: "+variant)
            measurements={arm:[] for arm in funcs};verdicts={}
            for fn in funcs.values():fn(ops)
            rng=random.Random(5101)
            for _ in range(9):
                arms=list(funcs);rng.shuffle(arms)
                for arm in arms:
                    start=time.perf_counter_ns();got=funcs[arm](ops);elapsed=time.perf_counter_ns()-start
                    measurements[arm].append(elapsed)
                    require(got==want,task+"/"+variant+"/"+arm+":"+repr(got))
                    verdicts[arm]=list(got)
            cases.append({"variant":variant,"operations":ops,"expected":want,"verdicts":verdicts,"elapsed_ns":measurements})
        rows.append({"task":task,"width":width,"kind":kind,"requirements":spec,"source_metrics":{k:count(v) for k,v in src.items()},"cases":cases})
    return rows

def supplemental():
    # Nonmatched lifecycle capabilities; not scored as equivalent proof or productivity.
    intent=q.ContractIR(2,tuple(q.state_eigen(x,observable=q.Observable.from_label(x)) for x in ("XX","ZZ")))
    source=q.Circuit(2).h(0).cx(0,1).h(1).h(1).snapshot()
    from qcontract.qiskit_adapter import to_qiskit,from_qiskit
    from qcontract.checked_rewrite import replay
    from qcontract.portable_report import make_report,check_report
    artifact=q.compile_checked(source,intent)
    require(len(artifact.program.operations)==2 and replay(source,artifact.program,artifact.evidence)=="valid","checked rewrite")
    require(Clifford(to_qiskit(source))==Clifford(to_qiskit(artifact.program)),"external equivalence")
    q.run_checked(artifact,intent)
    raw=make_report(artifact.program,intent)
    checked=check_report(artifact.program,intent,raw)
    require(checked.status=="valid" and all(x.verdict==P for x in checked.rows),"independent replay")
    require(from_qiskit(to_qiskit(source))==source,"Qiskit roundtrip")
    mutant=q.Circuit(2).h(0).cx(0,1).z(0).snapshot()
    states={"valid":q.verify(source,intent),"defect":q.verify(mutant,intent),
            "quota":q.verify(source,intent,max_work=1),"nonclifford":q.verify(q.Circuit(2).t(0).snapshot(),intent)}
    expected={"valid":[P,P],"defect":[F,P],"quota":["INCONCLUSIVE"]*2,"nonclifford":["UNSUPPORTED"]*2}
    status={}
    for k,v in states.items():
        require([x.status for x in v]==expected[k],"diagnostic state "+k)
        status[k]=[{"name":x.name,"status":x.status,"route":x.route,"quota":x.quota,"work":x.logical_work,"detail_type":type(x.detail).__name__} for x in v]
    def rejection(label,fn):
        try:fn()
        except (ValueError,TypeError,RuntimeError) as e:return {"label":label,"exception":type(e).__name__,"message":str(e)}
        raise RuntimeError("accepted "+label)
    m=QuantumCircuit(2,2);m.measure(0,0)
    errors=[rejection("compile-defect",lambda:q.compile_checked(mutant,intent)),
            rejection("compile-quota",lambda:q.compile_checked(source,intent,max_work=1)),
            rejection("compile-unsupported",lambda:q.compile_checked(q.Circuit(2).t(0).snapshot(),intent)),
            rejection("width-mismatch",lambda:q.verify(q.Circuit(1).snapshot(),intent)),
            rejection("duplicate-name",lambda:q.ContractIR(2,(intent.claims[0],intent.claims[0]))),
            rejection("migration-measurement",lambda:from_qiskit(m))]
    return {"checked_rewrite":"PASS","run_checked":"PASS","replay":"valid","qiskit_roundtrip":"PASS",
            "four_statuses":status,"rejections":errors,"scope":"QContract-only capability checks, no comparative proof or human metrics"}

def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    rows=paired(out);extras=supplemental()
    report={"schema":"qcontract.dx-calibration/v1","scope":"authored solution source metrics and machine execution, not developer time, cognitive load or agent trials",
        "python":sys.version,"versions":{k:md.version(k) for k in ("qcontract-p02-core-local","qcontract-p02-native-local","qiskit","stim")},
        "tasks":rows,"supplemental":extras}
    (out/"results.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({"tasks":len(rows),"cases":sum(len(r["cases"]) for r in rows),
        "claims_per_arm":sum(len(c["expected"]) for r in rows for c in r["cases"]),"negative_controls":len(extras["rejections"]),
        "source_lines":{arm:sum(r["source_metrics"][arm]["lines"] for r in rows) for arm in ("qcontract","qiskit")}}))
if __name__=="__main__":main()

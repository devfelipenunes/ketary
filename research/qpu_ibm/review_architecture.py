"""Static source import inventory and fresh-process local wheel checks."""
import ast, hashlib, importlib.metadata as im, json, re, statistics, subprocess, sys, time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/"packages/qcontract-core/src/qcontract"

def run():
    modules={p.stem:p for p in SRC.glob("*.py")}
    graph={k:set() for k in modules}; stats={}
    for name,p in modules.items():
        s=p.read_text(encoding="utf-8");t=ast.parse(s)
        external=set()
        for node in ast.walk(t):
            if isinstance(node,ast.ImportFrom):
                if node.level==1:
                    candidates=[node.module.split(".")[0]] if node.module else [a.name for a in node.names]
                    graph[name].update(k for k in candidates if k in modules)
                elif not node.level and node.module:
                    if node.module.startswith("qcontract."):
                        k=node.module.split(".")[1]
                        if k in modules:graph[name].add(k)
                    else:external.add(node.module.split(".")[0])
            if isinstance(node,ast.Import):
                external.update(a.name.split(".")[0] for a in node.names)
        stats[name]={"lines":len(s.splitlines()),"bytes":len(s.encode()),"external_import_roots":sorted(external)}
    def reachable(n):
        done=set();stack=list(graph[n])
        while stack:
            k=stack.pop()
            if k not in done:done.add(k);stack.extend(graph[k]-done)
        return done
    reach={n:reachable(n) for n in modules}
    components=sorted({tuple(sorted({m for m in reach[n] if n in reach[m]}|{n})) for n in modules if n in reach[n]})
    public=ast.parse(modules["__init__"].read_text())
    exports=next(ast.literal_eval(n.value) for n in public.body if isinstance(n,ast.Assign) and any(isinstance(a,ast.Name) and a.id=="__all__" for a in n.targets))
    d=im.distribution("qcontract-p02-core-local")
    installed=[d.locate_file(p) for p in d.files or []]
    installed_bytes=sum(p.stat().st_size for p in installed if p.is_file())
    checks={}
    for key,cmd in (("startup","pass"),("import","import qcontract")):
        samples=[]
        for _ in range(9):
            start=time.perf_counter_ns();subprocess.run([sys.executable,"-I","-c",cmd],check=True);samples.append(time.perf_counter_ns()-start)
        checks[key]={"samples_ns":samples,"median_ns":statistics.median(samples)}
    docs=ROOT/"docs/qcontract"
    rollback="1295b9465324816e3130cc95ec43dbbc24b893eccad6a34cb8fbdfa157f15dcb"
    recommended="0804fe690587a3bbd13c506bc251202a8ce4677ca2f90e6ed7e81df8f6f05a26"
    profile=(docs/"current-profile.md").read_text(encoding="utf-8")
    first_use=(docs/"alpha-performance-first-use.md").read_text(encoding="utf-8")
    if not all(h in profile for h in (rollback,recommended)):
        raise RuntimeError("Canonical recommendation/rollback identity mismatch")
    if recommended not in first_use or rollback in first_use:
        raise RuntimeError("First-use guide must identify only the recommended wheel")
    if "current-profile.md" not in (ROOT/"README.md").read_text() or "current-profile.md" not in (docs/"alpha-developer-guide.md").read_text():raise RuntimeError("Canonical guide not linked")
    # Clean first use: use installed package; no Qiskit or NumPy.
    smoke="""import importlib.util
from qcontract import Circuit, ContractIR, verify
assert importlib.util.find_spec('qiskit') is None
assert importlib.util.find_spec('numpy') is None
intent=ContractIR.states(2, XX='XX', ZZ='ZZ')
p=Circuit(2).h(0).cx(0,1).snapshot()
assert all(r.status=='PASS' for r in verify(p,intent))
m=Circuit.from_program(p).z(0).snapshot()
assert [r.status for r in verify(m,intent)]==['FAIL','PASS']
"""
    subprocess.run([sys.executable,"-I","-c",smoke],check=True)
    data={"modules":len(modules),"exports":exports,"edges":sum(map(len,graph.values())),"static_cycles":components,"graph":{k:sorted(v) for k,v in graph.items()},"module_metrics":stats,"installed_distribution_bytes":installed_bytes,"startup_and_import":checks,"canonical_docs_smoke":"PASS","limitations":"AST graph includes lazy/conditional imports; static cycles are not proof of runtime cycles. Installed bytes are not compressed wheel size. Shared CI timings exploratory."}
    Path("qpu-architecture-review.json").write_text(json.dumps(data,indent=2))
    print({k:data[k] for k in ("modules","edges","static_cycles","installed_distribution_bytes","canonical_docs_smoke")})
if __name__=="__main__":run()

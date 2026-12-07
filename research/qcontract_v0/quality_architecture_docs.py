"""Installed core architecture and supported API inventory; no runtime edits."""
import ast, importlib.metadata as md, inspect, json, sys, time, subprocess, statistics
from pathlib import Path
import qcontract as qc

ROOT=Path(__file__).resolve().parents[2]
EXPORTS=("ProgramIR","Observable","ContractIR","Circuit","transition","state_eigen","resources","ResourceLimits","ExecutionPolicy","verify","compile_checked","run_checked")
OPTIONAL={"bridge":{"_qcontract_native_api"},"qiskit_adapter":{"qiskit"},"reference_backend":{"numpy"}}

def reach(g,k):
    seen=set();todo=list(g[k])
    while todo:
        x=todo.pop()
        if x not in seen:seen.add(x);todo.extend(g[x]-seen)
    return seen

def cycles(g):
    r={k:reach(g,k) for k in g}
    return sorted({tuple(sorted({x for x in r[k] if k in r[x]}|{k})) for k in g if k in r[k]})

def main():
    d=md.distribution("qcontract-p02-core-local")
    unified=sys.argv[1:]==["--unified"]
    assert unified or not sys.argv[1:],sys.argv[1:]
    assert d.version==("0.1.0a0+quality.unified.1" if unified else "0.1.0a0")
    root=Path(qc.__file__).resolve().parent
    assert root.is_relative_to(Path(sys.prefix).resolve())
    modules={p.stem:p for p in root.glob("*.py")}
    eager={k:set() for k in modules};lazy={k:set() for k in modules};external={k:set() for k in modules}
    def walk(node,k,local=False):
        local=local or isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.Lambda))
        g=lazy if local else eager
        roots=[]
        if isinstance(node,ast.ImportFrom):
            if node.level==1:
                candidates=[node.module.split(".")[0]] if node.module else [x.name for x in node.names]
                g[k].update(x for x in candidates if x in modules)
            elif node.module:
                if node.module.startswith("qcontract."):
                    target=node.module.split(".")[1]
                    if target in modules:g[k].add(target)
                else:roots.append(node.module.split(".")[0])
        elif isinstance(node,ast.Import):
            roots.extend(x.name.split(".")[0] for x in node.names)
        for x in roots:
            if x not in sys.stdlib_module_names and x!="qcontract":
                assert local and x in OPTIONAL.get(k,set()),(k,x,"unexpected nonstdlib import")
                external[k].add(x)
        for child in ast.iter_child_nodes(node):walk(child,k,local)
    for k,p in modules.items():walk(ast.parse(p.read_text(encoding="utf-8")),k)
    assert not cycles(eager)
    full={k:eager[k]|lazy[k] for k in modules}
    assert cycles(full)==([] if unified else [("authoring_pilot","contracts")]),cycles(full)
    assert tuple(qc.__all__)==EXPORTS
    assert not any(x in sys.modules for x in ("qiskit","numpy","_qcontract_native_api","ketary"))
    ref=(ROOT/"docs/qcontract/quality-public-api.md").read_text(encoding="utf-8")
    inventory={name:str(inspect.signature(getattr(qc,name))) for name in EXPORTS}
    for name in EXPORTS:assert f"| `{name}` |" in ref,name
    for cmd in ("describe","init","check","verify","explain","export","run"):
        assert f"| `{cmd}` |" in ref,cmd
    members={}
    for name in EXPORTS:
        cls=getattr(qc,name)
        if not inspect.isclass(cls):continue
        for member,value in vars(cls).items():
            if member.startswith('_'):continue
            if isinstance(value,property):signature='property'
            elif isinstance(value,(classmethod,staticmethod)):signature=str(inspect.signature(getattr(cls,member)))
            elif inspect.isfunction(value):signature=str(inspect.signature(value))
            else:continue
            key=f'{name}.{member}';assert f'| `'+key+'` |' in ref,key
            members[key]=signature
    assert len(members)==28,members
    blocks=ref.split('```python\n')[1:]
    assert blocks
    for block in blocks:exec(compile(block.split('```',1)[0],'<quality-docs>','exec'),{})
    samples={}
    for key,code in (("startup","pass"),("import","import qcontract")):
        a=[]
        for _ in range(9):
            t=time.perf_counter_ns();subprocess.run([sys.executable,"-I","-c",code],check=True);a.append(time.perf_counter_ns()-t)
        samples[key]={"samples_ns":a,"median_ns":statistics.median(a)}
    result={"modules":len(modules),"eager_edges":sum(map(len,eager.values())),"all_edges":sum(map(len,full.values())),
            "eager_cycles":cycles(eager),"all_cycles":cycles(full),"optional_imports":{k:sorted(v) for k,v in external.items() if v},
            "exports":inventory,"documented_exports":len(EXPORTS),"documented_cli_commands":7,"documented_public_members":len(members),"members":members,"startup":samples,
            "scope":"AST and installed import boundaries; source metrics not proof of all dynamic imports or architecture perfection"}
    Path("quality-architecture-docs.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({k:result[k] for k in ("modules","eager_edges","all_edges","eager_cycles","all_cycles","documented_exports","documented_cli_commands","documented_public_members")}))
if __name__=="__main__":main()

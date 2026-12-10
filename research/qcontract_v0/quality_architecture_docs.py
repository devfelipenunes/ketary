"""Installed core architecture and supported API inventory; no runtime edits."""
import ast, importlib.metadata as md, inspect, json, sys, time, subprocess, statistics, re
from urllib.parse import urlsplit, unquote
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

ACTIVE_DOCS=("README.md","docs/qcontract/current-profile.md",
    "docs/qcontract/quality-public-api.md","docs/qcontract/quality-api-signatures.md",
    "docs/qcontract/quality-optional-profiles.md","docs/qcontract/v0-developer-reference.md",
    "docs/qcontract/alpha-performance-first-use.md","docs/qcontract/v0-preview.md",
    "docs/qcontract/v0-alpha-onboarding.md","docs/qcontract/alpha-developer-guide.md",
    "docs/qcontract/v0-local-release-identity.md",
    "docs/qcontract/lean-supported-profile.md","docs/qcontract/verification-first-positioning.md",
    "docs/qcontract/verification-first-final-closure.md")
def markdown_lines(path):
    fenced=False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("```"):
            fenced=not fenced
            continue
        if not fenced:yield line

def heading_ids(path):
    # ATX Markdown headings used by the active guides, GitHub-style slugs.
    # Not a general Markdown renderer; HTML anchors and external URLs excluded.
    used=set()
    for line in markdown_lines(path):
        match=re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$",line)
        if not match:continue
        title=match.group(1).lower()
        slug=re.sub(r"[^\w\- ]","",title).replace(" ","-")
        anchor=slug;i=1
        while anchor in used:anchor=f"{slug}-{i}";i+=1
        used.add(anchor)
    return used

def navigation():
    links=anchors=0
    for name in ACTIVE_DOCS:
        path=ROOT/name
        for line in markdown_lines(path):
            for raw in re.findall(r"\[[^\]]+\]\(([^)\s]+)\)",line):
                link=urlsplit(raw)
                if link.scheme or link.netloc:continue
                target=(path.parent/unquote(link.path)).resolve() if link.path else path
                assert target.is_relative_to(ROOT) and target.exists(),(name,raw)
                links+=1
                if link.fragment:
                    assert target.suffix==".md" and unquote(link.fragment) in heading_ids(target),(name,raw)
                    anchors+=1
    assert links>=30 and anchors>=4,(links,anchors)
    return {"documents":len(ACTIVE_DOCS),"local_destinations":links,"heading_anchors":anchors,
            "scope":"inline local Markdown links and ATX headings; external links excluded"}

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
    # Test actual imports and public lifecycle in a fresh process with optional
    # and retired dependencies actively denied, not just absent in the venv.
    guard = """import sys, importlib.abc
forbidden = {'numpy','qiskit','stim','_qcontract_native_api','ketary','research'}
attempts = []
class Guard(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in forbidden:
            attempts.append(fullname)
            raise ImportError('Forbidden optional dependency: '+fullname)
sys.meta_path.insert(0,Guard())
from qcontract import Circuit, ContractIR, verify
from qcontract.sdk_workflow import bind, SDKPolicy
p=Circuit(2).h(0).cx(0,1).snapshot()
intent=ContractIR.states(2,xx='XX',zz='ZZ')
flow=bind(intent)
r=flow.verify(p).require(portable=True)
assert flow.replay(p,r.evidence).established
m=Circuit.from_program(p).z(0).snapshot()
assert [v.status for v in verify(m,intent)]==['FAIL','PASS']
assert not flow.replay(m,r.evidence).established
assert not bind(intent,policy=SDKPolicy(max_work=1)).verify(p).accepted
assert not attempts,attempts
assert not forbidden.intersection(sys.modules)
"""
    subprocess.run([sys.executable,"-I","-c",guard],check=True)
    samples={}
    for key,code in (("startup","pass"),("import","import qcontract")):
        a=[]
        for _ in range(9):
            t=time.perf_counter_ns();subprocess.run([sys.executable,"-I","-c",code],check=True);a.append(time.perf_counter_ns()-t)
        samples[key]={"samples_ns":a,"median_ns":statistics.median(a)}
    result={"modules":len(modules),"eager_edges":sum(map(len,eager.values())),"all_edges":sum(map(len,full.values())),
            "eager_cycles":cycles(eager),"all_cycles":cycles(full),"optional_imports":{k:sorted(v) for k,v in external.items() if v},
            "exports":inventory,"documented_exports":len(EXPORTS),"documented_cli_commands":7,"documented_public_members":len(members),"members":members,"navigation":navigation(),"startup":samples,"dynamic_core_lifecycle_import_guard":"PASS",
            "scope":"AST and installed import boundaries; source metrics not proof of all dynamic imports or architecture perfection"}
    Path("quality-architecture-docs.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({k:result[k] for k in ("modules","eager_edges","all_edges","eager_cycles","all_cycles","documented_exports","documented_cli_commands","documented_public_members","navigation")}))
if __name__=="__main__":main()

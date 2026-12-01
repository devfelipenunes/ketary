"""Copy the committed private runtime for local-only QContract qualification.

Do not ship the research directory, benchmark executables, ctypes loaders,
or competing historical frontends. Select dependency closure explicitly.
Reference modules are retained for independent migration comparison. This is a provisional
distribution, not an upload or permanent namespace allocation.
"""
import ast,hashlib,json,pathlib,re,sys

ROOT=pathlib.Path(__file__).resolve().parents[2]
LAB=ROOT/"research"/"native_contract_engine"
PROJECT=ROOT/"packages"/"qcontract-native-api"
RUNTIME_SOURCES=PROJECT/"runtime_sources"
# Audited dependency closure, not an automatic recursive import sweep.
MODULES=(
    "native9","engine","sparse","round3","contract_forms11","consolidated12",
    "contracts15","monomial16","semantics25","independent20","structures21",
    "contracts18","noise17","facade17","router27","weighted27","weighted25",
    "dag22","expectation23","certificate23","spatial_evidence27","state29",
    "spatial26","unified24","prepared23","planner19","cuts21","logical14",
    "subspace10","candidate28","qualified30","qualified31",
)
# Extract only needed runtime declarations from legacy research modules
# that otherwise import benchmark/ctypes scaffolding. Fail if a selected
# declaration disappears. All mathematical bodies are unchanged.
SELECT={
    "engine":({"dataclasses","hashlib","json"},{"SCOPE","digest","valid_pauli","Obligation","Witness","Report","_add","difference","product_witness"}),
    "sparse":({"dataclasses"},{"Propagation","BudgetExceeded"}),
    "round3":({"qiskit.circuit.library"},{"CLASSES","CODES"}),
    "contracts18":({"dataclasses","fractions","math","facade17","consolidated12","native9","sparse","engine"},{"SumReport","admit_sum","exact_sum"}),
    "facade17":({"contract_forms11"},{"signed"}),
}

def canonical_text(path):
    # Hash repository text in canonical LF form, independent of checkout OS.
    return path.read_text(encoding="utf-8").encode("utf-8")

def extract(src,module):
    if module not in SELECT:return src
    imports,names=SELECT[module];found=set();parts=[];lines=src.splitlines(keepends=True)
    for node in ast.parse(src).body:
        include=False
        if isinstance(node,ast.Expr) and isinstance(node.value,ast.Constant) and isinstance(node.value.value,str):include=True
        elif isinstance(node,ast.Import):include=all(a.name in imports for a in node.names)
        elif isinstance(node,ast.ImportFrom):include=node.module in imports
        elif isinstance(node,(ast.FunctionDef,ast.ClassDef)):include=node.name in names;found.update([node.name] if include else [])
        elif isinstance(node,ast.Assign):
            actual={x.id for x in node.targets if isinstance(x,ast.Name)}
            include=bool(actual&names);found.update(actual&names)
        if include:
            start=min([node.lineno]+[d.lineno for d in getattr(node,"decorator_list",[])])
            parts.append("".join(lines[start-1:node.end_lineno]))
    if found!=names:raise ValueError((module,names-found))
    return "\n\n".join(parts)+"\n"

def rewrite(src,module):
    # All local imports become relative, including deferred imports.
    # No sys.path changes, no top-level research modules shipped.
    src=re.sub(r"(?m)^(\s*)from ([A-Za-z_]\w*) import ",lambda m:m[1]+"from "+("." if m[2] in MODULES else "")+m[2]+" import ",src)
    src=src.replace("import ketary_native_research as rn","import qcontract_native_alpha as rn")
    tree=ast.parse(src)
    forbidden={"ke"+"tary","qcontract_"+"legacy"}
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            if any(a.name.split(".")[0] in forbidden for a in node.names):raise ValueError((module,"retired import"))
        if isinstance(node,ast.ImportFrom) and node.level==0 and node.module:
            if node.module.split(".")[0] in forbidden:raise ValueError((module,"retired import"))
        if isinstance(node,ast.ImportFrom):
            if node.level==1 and node.module not in MODULES:raise ValueError((module,node.module))
            if node.level==0 and node.module and node.module.split(".")[0] in {"benchmark","test_engine","common5","ctypes"}:raise ValueError((module,node.module))
        if isinstance(node,ast.Import):
            if any(a.name.split(".")[0] in set(MODULES)|{"benchmark","test_engine","common5","ctypes"} for a in node.names):raise ValueError((module,node.names))
    return src

def verify_canonical():
    """Check the committed runtime against the old extractor, not build from it."""
    pkg=PROJECT/"src"/"_qcontract_native_api"
    private=pkg/"_core"
    assert {p.name for p in private.glob("*.py")}=={n+".py" for n in MODULES}|{"__init__.py"}
    expected_files={f"_core/{n}.py" for n in MODULES}|{"_core/__init__.py","__init__.py","__init__.pyi","py.typed"}
    actual_files={p.relative_to(pkg).as_posix() for p in pkg.rglob("*")
                  if p.is_file() and (p.suffix in (".py",".pyi") or p.name=="py.typed")}
    assert actual_files==expected_files, actual_files^expected_files
    manifest={}
    for name in MODULES:
        p=RUNTIME_SOURCES/(name+".py")
        raw=canonical_text(p)
        expected=rewrite(extract(raw.decode("utf-8"),name),name).encode("utf-8")
        actual=canonical_text(private/(name+".py"))
        if actual!=expected:raise ValueError("canonical runtime differs from reference: "+name)
        manifest[name]={"source_sha256":hashlib.sha256(raw).hexdigest(),"runtime_sha256":hashlib.sha256(actual).hexdigest()}
    api=canonical_text(pkg/"__init__.py");stub=canonical_text(pkg/"__init__.pyi")
    assert api==canonical_text(PROJECT/"api.py")
    assert stub==canonical_text(PROJECT/"api.pyi")
    assert (pkg/"py.typed").read_bytes()==b""
    manifest["public_api"]={"source_sha256":hashlib.sha256(api).hexdigest(),"stub_sha256":hashlib.sha256(stub).hexdigest()}
    return manifest


def stage(dest):
    import shutil
    dest=pathlib.Path(dest).resolve()
    if dest.exists():raise ValueError("stage directory must not exist")
    manifest=verify_canonical()
    pkg=dest/"src"/"_qcontract_native_api"
    source=PROJECT/"src"/"_qcontract_native_api"
    for p in sorted(source.rglob("*")):
        if p.is_file() and (p.suffix in (".py",".pyi") or p.name=="py.typed"):
            target=pkg/p.relative_to(source)
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(canonical_text(p))
    (pkg/"runtime-manifest.json").write_bytes(json.dumps(manifest,sort_keys=True,indent=2).encode("utf-8"))
    for name in ("LICENSE","README.md","pyproject.toml"):
        (dest/name).write_bytes(canonical_text(PROJECT/name))
    return {"modules":len(MODULES),"manifest":manifest,"distribution":"qcontract-p02-native-local","import":"_qcontract_native_api","scope":"tracked private runtime; local candidate only"}


def prepare_project():
    manifest=verify_canonical()
    pkg=PROJECT/"src"/"_qcontract_native_api"
    # Generate metadata only. The build reads tracked Python files directly.
    (pkg/"runtime-manifest.json").write_bytes(json.dumps(manifest,sort_keys=True,indent=2).encode("utf-8"))
    return {"modules":len(MODULES),"manifest":manifest,
            "distribution":"qcontract-p02-native-local","import":"_qcontract_native_api",
            "scope":"direct build; tracked runtime source unchanged"}


if __name__=="__main__":
    result=prepare_project() if sys.argv[1]=="--prepare-project" else stage(sys.argv[1])
    print(json.dumps(result,indent=2))


"""Copy the committed private runtime for local-only QContract qualification.

Do not ship the research directory, benchmark executables, ctypes loaders,
or competing historical frontends. Select dependency closure explicitly.
The qualified source identities are pinned in Git history. This is a provisional
distribution, not an upload or permanent namespace allocation.
"""
import ast,hashlib,json,pathlib,re,sys

ROOT=pathlib.Path(__file__).resolve().parents[2]
LAB=ROOT/"research"/"native_contract_engine"
PROJECT=ROOT/"packages"/"qcontract-native-api"
# Audited dependency closure, not an automatic recursive import sweep.
MODULES=(
    "native9","engine","sparse","round3","contract_forms11","consolidated12",
    "contracts15","monomial16","semantics25","independent20","structures21",
    "contracts18","noise17","facade17","router27","weighted27","weighted25",
    "dag22","expectation23","certificate23","spatial_evidence27","state29",
    "spatial26","unified24","prepared23","planner19","cuts21","logical14",
    "subspace10","candidate28","qualified30","qualified31",
)
REFERENCE=ROOT/"docs/qcontract/native-source-closure.json"
PREFIX="packages/qcontract-native-api/src/_qcontract_native_api/"


def canonical_text(path):
    return path.read_text(encoding="utf-8").encode("utf-8")


def git_blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()


def verify_canonical():
    """Validate tracked files against the previously qualified immutable tree."""
    data=json.loads(REFERENCE.read_text(encoding="utf-8"))
    assert data["schema"]=="qcontract.native-source-closure/v1"
    assert data["reference_commit"]=="a29a23f81870252d30700afe9320ca7280252b04"
    pkg=PROJECT/"src"/"_qcontract_native_api"
    expected={f"_core/{n}.py" for n in MODULES}|{"_core/__init__.py","__init__.py","__init__.pyi","py.typed"}
    actual={p.relative_to(pkg).as_posix() for p in pkg.rglob("*")
            if p.is_file() and (p.suffix in (".py",".pyi") or p.name=="py.typed")}
    assert actual==expected, actual^expected
    frozen={row["path"].removeprefix(PREFIX):row["blob"] for row in data["canonical_files"]}
    assert len(data["canonical_files"])==len(frozen)==len(expected) and set(frozen)==expected
    for name in expected:
        raw=canonical_text(pkg/name)
        assert git_blob(raw)==frozen[name], ("reference mismatch",name)
        if name.endswith(".py"):
            for node in ast.walk(ast.parse(raw)):
                if isinstance(node,ast.ImportFrom) and node.level==0:
                    assert (node.module or "").split(".")[0] not in set(MODULES)|{"benchmark","test_engine","common5","ctypes","ketary","qcontract_v0_preview","ketary_native_research"}
                if isinstance(node,ast.Import):
                    assert all(a.name.split(".")[0] not in set(MODULES)|{"benchmark","test_engine","common5","ctypes","ketary","qcontract_v0_preview","ketary_native_research"} for a in node.names)
    manifest={}
    for name in MODULES:
        digest=hashlib.sha256(canonical_text(pkg/"_core"/(name+".py"))).hexdigest()
        manifest[name]={"source_sha256":digest,"runtime_sha256":digest}
    manifest["public_api"]={"source_sha256":hashlib.sha256(canonical_text(pkg/"__init__.py")).hexdigest(),
                           "stub_sha256":hashlib.sha256(canonical_text(pkg/"__init__.pyi")).hexdigest()}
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


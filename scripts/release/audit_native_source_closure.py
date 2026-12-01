"""Independently bind source retirement to the approved checkpoint."""
import ast,json,subprocess,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
MANIFEST=ROOT/"docs/qcontract/native-source-closure.json"

def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()

def main():
    archive=Path(sys.argv[1]).resolve()
    data=json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert git(archive,"rev-parse","HEAD")==data["reference_commit"]=="a29a23f81870252d30700afe9320ca7280252b04"
    canonical=data["canonical_files"];retired=data["retired_files"]
    assert len(canonical)==36 and len(retired)==141
    assert len({x["path"] for x in canonical+retired})==len(canonical)+len(retired)
    for row in canonical+retired:
        assert git(archive,"rev-parse","HEAD:"+row["path"])==row["blob"],row
    for row in canonical:
        assert git(ROOT,"rev-parse","HEAD:"+row["path"])==row["blob"],row
    for row in retired:
        assert not (ROOT/row["path"]).exists(),row
    files=git(ROOT,"ls-files").splitlines()
    retired_paths={row["path"] for row in retired}
    old_modules={Path(p).stem for p in retired_paths if p.startswith("research/native_contract_engine/") and p.endswith(".py")}
    direct=[];ambiguous=[];documentary=[]
    for path in files:
        p=ROOT/path
        if p.suffix not in (".py",".yml",".yaml",".toml",".sh",".md"):continue
        if p.resolve()==Path(__file__).resolve():continue
        text=p.read_text(encoding="utf-8")
        hits=sorted(s for s in retired_paths if s in text)
        if hits:
            (documentary if p.suffix==".md" else direct).append({"path":path,"references":hits})
        if p.suffix==".py":
            for n in ast.walk(ast.parse(text)):
                modules=[n.module or ""] if isinstance(n,ast.ImportFrom) and n.level==0 else [a.name for a in n.names] if isinstance(n,ast.Import) else []
                for module in modules:
                    if module.startswith("research.native_contract_engine.") and module.rsplit(".",1)[-1] in old_modules:
                        direct.append({"path":path,"import":module})
                    elif module in old_modules:
                        ambiguous.append({"path":path,"import":module})
    report={"status":"review-required" if direct else "passed","reference_commit":data["reference_commit"],
            "head":git(ROOT,"rev-parse","HEAD"),"verified_blobs":len(canonical)+len(retired),
            "retired_files":len(retired),"canonical_files":len(canonical),
            "direct_executable_references":direct,"ambiguous_bare_imports":ambiguous,
            "historical_documentary_references":documentary,
            "scope":"exact Git identity, literal paths and AST import inventory; not dynamic call graph proof"}
    print(json.dumps(report,indent=2))
    assert not direct,direct

if __name__=="__main__":main()

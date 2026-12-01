"""Reconcile the current CI inventory with the pinned retirement manifest."""
import hashlib,json,pathlib,re
ROOT=pathlib.Path(__file__).resolve().parents[2]
def main():
    manifest=json.loads((ROOT/"docs/repository-retirement.json").read_text())
    retired={x["path"]:x["git_blob_sha"] for x in manifest["removed"] if x["path"].startswith(".github/workflows/")}
    expected=set(manifest["retained_workflows"])|{".github/workflows/qcontract-repository-surface.yml"}
    actual={p.relative_to(ROOT).as_posix():p for p in (ROOT/".github/workflows").glob("*.yml")}
    assert set(actual)==expected
    assert not set(actual)&set(retired)
    assert all(re.fullmatch("[0-9a-f]{40}",s) for s in retired.values())
    rows=[]
    for name,p in sorted(actual.items()):
        raw=p.read_bytes();s=raw.decode()
        rows.append({"file":name,"sha256":hashlib.sha256(raw).hexdigest(),
                     "name":re.search(r"(?m)^name:\s*(.+)$",s).group(1),
                     "broad_research_trigger":"'research/native_contract_engine/**'" in s,
                     "native_build_mentions":s.count("maturin build")})
    print(json.dumps({"workflow_count":len(rows),"retired_count":len(retired),
                      "retired_paths":retired,"archive_commit":manifest["base"],
                      "workflows":rows,"scope":"Exact static inventory, not equivalent coverage, required-check approval or retirement authorization."},indent=2))
if __name__=="__main__":main()

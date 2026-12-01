"""Read-only pre/post workflow inventory; no coverage equivalence claim."""
import hashlib,json,pathlib,re
ROOT=pathlib.Path(__file__).resolve().parents[2]

def main():
    rows=[]
    manifest=ROOT/"docs/repository-retirement.json"
    retired=[]
    if manifest.exists():
        d=json.loads(manifest.read_text(encoding="utf-8"))
        assert d["schema"]=="qcontract.repository-retirement/v1"
        expected=set(d["retained_workflows"])|{".github/workflows/qcontract-repository-surface.yml"}
        actual={p.relative_to(ROOT).as_posix() for p in (ROOT/".github/workflows").glob("*.yml")}
        assert actual==expected,(actual-expected,expected-actual)
        retired=[r for r in d["removed"] if r["path"].startswith(".github/workflows/")]
        assert len({r["path"] for r in retired})==len(retired)
        assert all(re.fullmatch("[0-9a-f]{40}",r["git_blob_sha"]) and not (ROOT/r["path"]).exists() for r in retired)
        former_native=[r for r in retired if pathlib.Path(r["path"]).name.startswith("contract-engine-") or pathlib.Path(r["path"]).name=="native-contract-engine.yml"]
        assert len(former_native)+2>=32
    for p in sorted((ROOT/".github/workflows").glob("*.yml")):
        raw=p.read_bytes();s=raw.decode()
        if not manifest.exists() and not (p.name.startswith("contract-engine-") or p.name in ("native-contract-engine.yml","native-dependency-audit.yml","qcontract-alpha.yml")):continue
        name=re.search(r"(?m)^name:\s*(.+)$",s).group(1)
        broad="'research/native_contract_engine/**'" in s or '"research/native_contract_engine/**"' in s
        commands=[l.strip() for l in s.splitlines() if re.search(r"python .*?(front_|test_engine|smoke9|benchmark|qualify\.py)|maturin build|cargo audit|pip.audit|platform30",l)]
        kind="required-candidate" if p.name in ("native-dependency-audit.yml","qcontract-alpha.yml") else "review"
        rows.append({"file":p.name,"name":name,"sha256":hashlib.sha256(raw).hexdigest(),"broad_research_trigger":broad,"native_build_mentions":s.count("maturin build"),"commands":commands,"classification":kind,"retirement_approved":False})
    if not manifest.exists():assert len(rows)>=32
    assert {"native-dependency-audit.yml","qcontract-alpha.yml"}<={r["file"] for r in rows}
    print(json.dumps({"workflow_count":len(rows),"broad_trigger_count":sum(r["broad_research_trigger"] for r in rows),"explicit_native_build_count":sum(bool(r["native_build_mentions"]) for r in rows),"workflows":rows,"retired_workflows":retired,"coverage_equivalence_established":False,"required_check_configuration_verified":False,"scope":"static inventory of retained workflows and retired blob identities; not executed-job count or coverage equivalence"},indent=2))
if __name__=="__main__":main()

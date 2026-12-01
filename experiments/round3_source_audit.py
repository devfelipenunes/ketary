"""Audit prospective native source canonicalization, without editing SDK."""
import hashlib,json,subprocess,sys,tempfile,tomllib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(out):
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp)/"stage"
        manifest=json.loads(subprocess.check_output([sys.executable,str(ROOT/"research/native_contract_engine/alpha/stage_native.py"),str(stage)],text=True))
        src=ROOT/"packages/qcontract-native-engine/pyo3";rows=[]
        for name,row in manifest.items():
            old=(src/name).read_text(encoding="utf-8").encode()
            staged=(stage/name).read_bytes()
            assert hashlib.sha256(old).hexdigest()==row["source_sha256"]
            assert hashlib.sha256(staged).hexdigest()==row["staged_sha256"]
            assert (old if name=="LICENSE" else old.replace(b"ketary-native-research",b"qcontract-native-alpha-local").replace(b"ketary_native_research",b"qcontract_native_alpha"))==staged
            rows.append({"path":name,"changed":old!=staged,"source_sha256":row["source_sha256"],"staged_sha256":row["staged_sha256"]})
        before=tomllib.loads((src/"Cargo.lock").read_text());after=tomllib.loads((stage/"Cargo.lock").read_text())
        # Normalize exact renamed root package, preserve all remaining lock records.
        for p in before["package"]:
            if p["name"]=="ketary-native-research":p["name"]="qcontract-native-alpha-local"
        assert before==after
        cfg=tomllib.loads((stage/"Cargo.toml").read_text());assert cfg["lib"]["name"]=="qcontract_native_alpha"
        report={"schema":"qcontract.round3-native-source-audit/v1","files":rows,"changed":sum(r["changed"] for r in rows),"lock_graph_equal":True,"staged_lib":cfg["lib"]["name"],"scope":"prospective exact source-stage closure only, no ABI/rebuild claim or registry action"}
        Path(out).write_text(json.dumps(report));print(json.dumps(report))
if __name__=="__main__":main(sys.argv[1])

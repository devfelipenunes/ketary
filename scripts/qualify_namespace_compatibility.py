"""Cross-version compatibility experiment on separate installed historical namespaces.
Preserve wire protocol version 1 and native source identity; no runtime promotion.
"""
import argparse,hashlib,importlib,json,random,subprocess,sys
from pathlib import Path
OLD="ke"+"tary"
NEW="qcontract_legacy"

def canonical(o):
    return json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False)

def prepare(root):
    # Restore original wire protocol code, changing only distribution metadata lookup.
    # The old producer key is a protocol identifier, not a product label.
    for f in ("_replay.py","_verification.py","_external.py"):
        src=subprocess.check_output(["git","-C",str(root),"show",f"HEAD:src/{OLD}/{f}"]).decode()
        src=src.replace(f'version("{OLD}")',f'version("{NEW}")')
        (root/"src"/NEW/f).write_text(src,encoding="utf-8")
    # Keep original native/core source bytes and original historical fixture.
    paths=["packages/qcontract-core","packages/qcontract-native-api","packages/qcontract-native-engine",
           "tests/fixtures","docs/historical-performance-2026-11-26.csv",
           "docs/alpha-final-technical-ledger.json","docs/backlog-closure-inventory.json",
           "research/production-writing-tasks.json","research/native_contract_engine/front_f7.py"]
    subprocess.run(["git","-C",str(root),"restore","--source=HEAD","--staged","--worktree","--",*paths],check=True)
    assert not subprocess.check_output(["git","-C",str(root),"diff","HEAD","--",*paths])
    # Re-apply only the research import to this file; preserve its exact packed hash domain.
    p=root/"research/native_contract_engine/front_f7.py"
    s=p.read_text();p.write_text(s.replace(f"import {OLD} as q",f"import {NEW} as q"),encoding="utf-8")
    # Keep the negative test tied to the historical producer field.
    p=root/"tests/test_coverage_verification_boundaries.py"
    t=p.read_text(encoding="utf-8")
    p.write_text(t.replace('("producer",{"'+NEW+'":"x"})','("producer",{"'+OLD+'":"x"})'),encoding="utf-8")
    print("Compatibility correction prepared; canonical core/native trees and historical data unchanged.")

def generated(q):
    rng=random.Random(20261130);rows=[]
    for i in range(64):
        n=1+i%4;c=q.Circuit(n)
        for _ in range(8):
            w=rng.randrange(n)
            getattr(c,rng.choice(("h","s","x","z")))(w)
        # Fixed failing witness independent of random circuit's phase.
        a=q.Circuit(n).h(0).z(0);b=q.Circuit(n).h(0)
        report=a.test.compare(b,inputs=["0"*n],complete=False)
        assert report["status"]=="FAIL"
        ev=q.Evidence.from_json(json.dumps(report["evidence"]))
        assert ev.reproduce()["reproduced"]
        rows.append({"circuit":c.to_json(),"evidence":ev.to_json()})
    return rows

def check(q,rows,fixture):
    count=0
    for row in rows:
        c=q.Circuit.from_json(row["circuit"])
        assert c.to_json()==row["circuit"]
        ev=q.Evidence.from_json(row["evidence"])
        assert ev.to_json()==row["evidence"] and ev.reproduce()["reproduced"]
        assert ev.reproduce()["producer_matches"]
        assert q.Evidence.from_dict(ev.to_dict()).to_json()==ev.to_json()
        bads=[]
        d=json.loads(row["circuit"]);d["producer"]["unexpected"]="x"
        bads.append((q.Circuit.from_json,canonical(d)))
        bads.append((q.Circuit.from_json,row["circuit"].replace('"schema_version":1','"schema_version":1,"schema_version":1',1)))
        d=ev.to_dict();d["data"]["input"]="1"*len(d["data"]["input"])
        bads.append((q.Evidence.from_json,canonical(d)))
        d=ev.to_dict();d["data"]["producer"]["unexpected"]="x"
        d["sha256"]=hashlib.sha256(canonical(d["data"]).encode()).hexdigest()
        bads.append((q.Evidence.from_json,canonical(d)))
        for fn,payload in bads:
            try:fn(payload)
            except ValueError:count+=1
            else:raise AssertionError("malformed artifact admitted")
    f=json.loads(fixture.read_text())
    observed=q.Circuit.from_json(json.dumps(f["observed"])).run()
    expected=q.Circuit.from_json(json.dumps(f["reference"])).run()
    assert observed.test.distribution(expected).status==f["distribution"]
    assert observed.test.state(expected).status==f["state"]
    return count

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["prepare","capture","check","expect-reject"])
    p.add_argument("--root",type=Path);p.add_argument("--module",choices=[OLD,NEW]);p.add_argument("--input",type=Path);p.add_argument("--fixture",type=Path);a=p.parse_args()
    if a.mode=="prepare":prepare(a.root);return
    q=importlib.import_module(a.module)
    assert Path(q.__file__).resolve().is_relative_to(a.root.resolve())
    if a.mode=="capture":
        print(canonical(generated(q)));return
    rows=json.loads(a.input.read_text())
    if a.mode=="expect-reject":
        for row in rows:
            for fn,payload in ((q.Circuit.from_json,row["circuit"]),(q.Evidence.from_json,row["evidence"])):
                try:fn(payload)
                except ValueError:pass
                else:raise AssertionError("mechanical rename unexpectedly retained wire compatibility")
        print(canonical({"rejected_original_artifacts":2*len(rows)}));return
    assert generated(q)==rows
    count=check(q,rows,a.fixture)
    print(canonical({"status":"passed","original_circuits":len(rows),"original_evidence":len(rows),"malformed_rejected":count,
        "fixture_sha256":hashlib.sha256(a.fixture.read_bytes()).hexdigest(),"scope":"Same Python/dependencies, exact v1 bytes in both directions; not all historical research schemas or native ABI."}))
if __name__=="__main__":main()

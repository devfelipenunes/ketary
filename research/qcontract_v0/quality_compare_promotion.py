"""Compare three independently produced promotion ledgers without modifying wheels."""
import json,sys
from pathlib import Path

def main():
    root=Path(sys.argv[1])
    platforms=("ubuntu-22.04","windows-latest","macos-15")
    rows={os:json.loads((root/f"quality-promotion-rehearsal-{os}"/"quality-promotion-rehearsal.json").read_text(encoding="utf-8")) for os in platforms}
    base=rows[platforms[0]]
    for os,row in rows.items():
        assert row["rollback"]=="PASS" and row["corrupt_record_rejected"] is True,os
        for key in ("baseline","candidate","changed_runtime_files","identical_exchange_files","candidate_members","forward","backward"):
            if row[key]!=base[key]:
                if key=="candidate_members":
                    diff=sorted(n for n in set(row[key])|set(base[key]) if row[key].get(n)!=base[key].get(n))
                    raise AssertionError((os,key,diff))
                raise AssertionError((os,key,row[key],base[key]))
    result={"platforms":list(platforms),"baseline_sha256":base["baseline"]["sha256"],"candidate_sha256":base["candidate"]["sha256"],
            "candidate_members":len(base["candidate_members"]),"exchange_files":len(base["identical_exchange_files"]),
            "rollback":"PASS","matrix_identity":"PASS","scope":"normalized local wheels, no public publication"}
    Path("quality-promotion-matrix.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result))
if __name__=="__main__":main()

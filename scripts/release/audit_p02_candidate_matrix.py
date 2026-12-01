"""Audit separately uploaded, exact tested P02 candidate artifacts."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from email.parser import BytesParser
import zipfile
from qualify_relocated_runtime import audit_record

EXPECTED = {
    "qcontract_p02_core_local": ("qcontract-p02-core-local", "0.1.0a0"),
    "qcontract_p02_native_local": ("qcontract-p02-native-local", "0.1.0a3"),
    "qcontract_native_alpha_local": ("qcontract-native-alpha-local", "0.1.0"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inspect(folder, commit):
    bundle = folder / "p02-candidate-bundle"
    m = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    require(m["schema"] == "qcontract.p02-local-candidate/v1" and m["commit"] == commit, "manifest identity")
    require(m["public_release_authorized"] is False, "release authorization")
    require(len(m["wheels"]) == 3, "wheel count")
    files = {}
    for row in m["wheels"]:
        name = row["file"]
        require(re.fullmatch(r"[A-Za-z0-9_.+-]+\.whl", name), "wheel filename")
        prefix = name.split("-")[0]
        require(prefix in EXPECTED and prefix not in files, "wheel identity")
        path = bundle / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        require(digest == row["sha256"], "wheel digest")
        require(audit_record(path) == row["record_entries"], "RECORD count")
        with zipfile.ZipFile(path) as w:
            metadata, = [n for n in w.namelist() if n.endswith(".dist-info/METADATA")]
            meta = BytesParser().parsebytes(w.read(metadata))
            require((meta["Name"],meta["Version"]) == EXPECTED[prefix], "distribution metadata")
            require(meta["License-Expression"] == "Apache-2.0", "license declaration")
        files[prefix] = {"file":name,"sha256":digest,"record_entries":row["record_entries"]}
    require(set(files) == set(EXPECTED), "wheel set")
    require({p.name for p in bundle.glob("*.whl")} == {v["file"] for v in files.values()}, "extra wheel")
    api = json.loads((folder/"p02-api-parity.json").read_text(encoding="utf-8"))
    report = json.loads((folder/"p02-relocated-runtime.json").read_text(encoding="utf-8"))
    require(len(api["exports"]) == 12 and len(set(api["exports"])) == 12, "exports")
    require([r["producer"] for r in api["reports"]] == ["PASS","FAIL","INCONCLUSIVE","UNSUPPORTED"], "producer")
    require([r["checker"] for r in api["reports"]] == ["valid","valid","partial","partial"], "checker")
    require(report["status"]=="passed" and report["domains"]["families"]==10, "domain gate")
    require(report["applications"]["matched"]==25 and report["applications"]["expected_cases"]==157, "application gate")
    require(report["pure_wheel_clean_rebuilds"]==2 and report["core_uninstall_preserves_native"] is True, "lifecycle gate")
    require(report["record_entries"] == {v["file"]:v["record_entries"] for v in files.values()}, "record evidence binding")
    require(api["adversarial_controls"]==16,"adversarial gate")
    require(report["ffi_controls"]=={"positive":3,"invalid":16,"budget_rejection":1,
                                    "schema":1,"qiskit_installed":False},"FFI admission")
    require(report["native_without_qiskit"]==report["domains"],"optional dependency parity")
    core=report["installed_core_controls"]
    require([r["width"] for r in core["qualify_preview.py"]["cases"]]==[2,16,1024],"checked lifecycle")
    require(core["qualify_first_use.py"]["status"]=="passed" and len(core["qualify_first_use.py"]["commands"])==11,"CLI controls")
    require(core["proposed_document_blocks"]>=1,"installed docs")

    source=json.loads((folder/"p02-canonical-source.json").read_text(encoding="utf-8"))
    patch=(folder/"p02-canonical-source-tree.txt").read_bytes()
    require(source["status"]=="passed" and source["commit"]==commit,"source checkpoint")
    require(source["direct_core_build"] is True and source["native_identity_extraction"] is True,"source ownership gate")
    require(source["source_tree_matches_head"] is True and source["source_tree_sha256"]==hashlib.sha256(patch).hexdigest(),"source tree integrity")
    require(source["reference_sources_retired"] is True and source["native_extraction_removed"] is True and source["direct_native_build"] is True and source["canonical_sources_committed"] is True,"scope")
    require(source["public_release_authorized"] is False,"source authorization")
    expected={v["file"]:{"sha256":v["sha256"],"record_entries":v["record_entries"]}
              for k,v in files.items() if k.startswith("qcontract_p02_")}
    require(source["pure_wheels_equal_to_tested_candidate"]==expected,"source build artifact binding")
    require(source["core_smoke"]==report["core_after_native_uninstall"],"source build smoke parity")
    return {"wheels":files,"api":api,"families":10,"applications":25,"cases":157,
            "source":{"tree_sha256":source["source_tree_sha256"],
                      "remaining_reference_file_counts":{k:len(v) for k,v in source["remaining_consumer_inventory"].items()}}}



def main():
    p=argparse.ArgumentParser()
    p.add_argument("--commit",required=True)
    p.add_argument("root",type=Path)
    a=p.parse_args()
    platforms=("ubuntu-22.04","windows-latest","macos-15")
    require({x.name for x in a.root.iterdir()}==set(platforms),"platform set")
    rows={os:inspect(a.root/os,a.commit) for os in platforms}
    for prefix in ("qcontract_p02_core_local","qcontract_p02_native_local"):
        require(len({r["wheels"][prefix]["sha256"] for r in rows.values()})==1, "pure wheel differs: "+prefix)
    # Signature formatting can vary by Python patch version; portable reports must not.
    require(all(r["api"]["reports"]==rows[platforms[0]]["api"]["reports"] for r in rows.values()),"portable report differs")
    print(json.dumps({"status":"passed","commit":a.commit,"platforms":rows,
                      "native_binary_reproducibility_claimed":False,"publication_authorized":False},indent=2))


if __name__=="__main__":
    main()

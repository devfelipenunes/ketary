"""Credential-free verification of locally supplied original research ZIPs."""
import hashlib,json,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
    manifest=json.loads((ROOT/"docs/qcontract/quality-science-reproduction-manifest.json").read_text(encoding="utf-8"))
    folder=Path(sys.argv[1])
    files=0
    for row in manifest["archives"]:
        archive=folder/f"github-actions-artifact-{row['id']}.zip"
        if hashlib.sha256(archive.read_bytes()).hexdigest()!=row["sha256"]:raise ValueError(f"archive hash {row['id']}")
        with zipfile.ZipFile(archive) as z:
            names=z.namelist()
            if len(names)!=len(set(names)) or set(names)!=set(row["files"]) or z.testzip() is not None:raise ValueError("ZIP inventory/CRC")
            for name,digest in row["files"].items():
                if hashlib.sha256(z.read(name)).hexdigest()!=digest:raise ValueError(name)
                files+=1
    print(json.dumps({"archives":len(manifest["archives"]),"files":files,"integrity":"PASS","authenticity":"not established by hashes alone"}))
if __name__=="__main__":main()

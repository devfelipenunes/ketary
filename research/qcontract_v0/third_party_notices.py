"""Collect upstream license/notice texts for the resolved public Cargo graph.

Conservative: includes build/dev/other-target crates, not only linked code.
Metadata and included texts are not independent legal clearance. No network
beyond Cargo's normal locked dependency resolution.
"""
import hashlib,json,pathlib,subprocess,sys

REGISTRIES={"registry+https://github.com/rust-lang/crates.io-index","registry+https://index.crates.io"}
PREFIXES=("license","licence","copying","copyright","notice")
MAX_FILE=2_000_000
MAX_TOTAL=16_000_000

def collect(crate):
    meta=json.loads(subprocess.check_output(["cargo","metadata","--locked","--format-version","1",
                  "--manifest-path",str(crate/"Cargo.toml")],text=True))
    root=meta["resolve"]["root"]
    records=[]
    parts=["QContract native dependency notices\n"
           "Conservative locked Cargo resolution; includes build/dev/other-target packages.\n"
           "License expressions are upstream declarations. Not legal clearance.\n"]
    total=0
    for p in sorted(meta["packages"],key=lambda r:(r["name"],r["version"],r["id"])):
        if p["id"]==root and p["source"] is None:continue
        if p["source"] not in REGISTRIES:raise ValueError("unexpected dependency source")
        base=pathlib.Path(p["manifest_path"]).resolve().parent
        paths={x for x in base.iterdir() if x.is_file() and x.name.lower().startswith(PREFIXES)}
        if p.get("license_file"):
            paths.add(base/p["license_file"])
        if not p.get("license") or not paths:raise ValueError("missing upstream license expression or text: "+p["name"])
        entry={"name":p["name"],"version":p["version"],"license":p["license"],"files":[]}
        parts.append(f"\n=== {p['name']} {p['version']} ({p['license']}) ===\n")
        for path in sorted(paths,key=lambda x:str(x.relative_to(base))):
            resolved=path.resolve()
            if not resolved.is_relative_to(base) or path.is_symlink():raise ValueError("unsafe license path")
            with path.open("rb") as f:raw=f.read(MAX_FILE+1)
            total+=len(raw)
            if not raw or len(raw)>MAX_FILE or total>MAX_TOTAL:raise ValueError("notice size bound")
            rel=path.relative_to(base).as_posix()
            text=raw.decode("utf-8").replace("\r\n","\n")
            parts.append(f"\n--- {rel} ---\n"+text+"\n")
            entry["files"].append({"path":rel,"sha256":hashlib.sha256(raw).hexdigest()})
        records.append(entry)
    raw="".join(parts).encode("utf-8")
    (crate/"THIRD_PARTY_NOTICES.txt").write_bytes(raw)
    pyproject=crate/"pyproject.toml"
    data=pyproject.read_text(encoding="utf-8")
    old='license-files = ["LICENSE"]'
    if data.count(old)!=1:raise ValueError("staged license metadata changed")
    pyproject.write_bytes(data.replace(old,'license-files = ["LICENSE", "THIRD_PARTY_NOTICES.txt"]').encode("utf-8"))
    return {"schema":"qcontract.cargo-notices/v1","packages":records,
            "notices_sha256":hashlib.sha256(raw).hexdigest(),"scope":"locked public crate license texts; not complete wheel legal clearance"}

def main():
    print(json.dumps(collect(pathlib.Path(sys.argv[1]).resolve()),indent=2))
if __name__=="__main__":main()

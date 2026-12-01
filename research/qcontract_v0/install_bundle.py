"""Install a trusted, previously qualified local wheel bundle in one command.

The manifest must be obtained from a trusted artifact channel; SHA-256
detects accidental or subsequent corruption, not a malicious manifest.
This helper is not an offline resolver or signature verifier.
"""
import argparse,hashlib,json,pathlib,re,subprocess,sys
from importlib import metadata

SCHEMA="qcontract.local-wheel-bundle/v1"
PREFIXES=("qcontract_native_alpha_local-","qcontract_p02_native_local-","qcontract_p02_core_local-")
HEX=re.compile(r"[0-9a-f]{64}\Z")
WHEEL=re.compile(r"[A-Za-z0-9_.+-]+\.whl\Z")

def checked_files(bundle):
    root=pathlib.Path(bundle).resolve()
    with (root/"manifest.json").open("rb") as f:raw=f.read(65537)
    if len(raw)>65536:raise ValueError("manifest cap")
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate manifest key")
            d[k]=v
        return d
    manifest=json.loads(raw,object_pairs_hook=unique)
    if type(manifest) is not dict or manifest.get("schema")!=SCHEMA:
        raise ValueError("bundle schema")
    commit=manifest.get("commit")
    if type(commit) is not str or not re.fullmatch("[0-9a-f]{40}",commit):
        raise ValueError("commit identity")
    rows=manifest.get("wheels")
    if type(rows) is not list or len(rows)!=3:raise ValueError("three wheels required")
    found={};paths=[]
    for row in rows:
        if type(row) is not dict or set(row)!={"file","sha256"}:raise ValueError("wheel entry")
        name,digest=row["file"],row["sha256"]
        if type(name) is not str or not WHEEL.fullmatch(name) or type(digest) is not str or not HEX.fullmatch(digest):
            raise ValueError("wheel identity")
        kind=next((p for p in PREFIXES if name.startswith(p)),None)
        if kind is None or kind in found:raise ValueError("unexpected wheel set")
        path=root/name
        if path.is_symlink() or not path.is_file():raise ValueError("wheel not a regular bundle file")
        if path.stat().st_size>256*1024*1024:raise ValueError("wheel size cap")
        with path.open("rb") as f:actual=hashlib.file_digest(f,"sha256").hexdigest()
        if actual!=digest:raise ValueError("wheel hash mismatch: "+name)
        found[kind]=name;paths.append(path)
    if {p.name for p in root.glob("*.whl")}!=set(found.values()):raise ValueError("unexpected extra wheel")
    return manifest,paths

def require_fresh_environment(prefix,base_prefix,version,distributions):
    if tuple(version[:2])!=(3,12) or prefix==base_prefix:
        raise ValueError("run from a fresh CPython 3.12 virtual environment")
    config=pathlib.Path(prefix)/"pyvenv.cfg"
    entries={}
    for line in config.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            k,v=line.split("=",1)
            entries[k.strip().lower()]=v.strip().lower()
    if entries.get("include-system-site-packages")!="false":
        raise ValueError("system site-packages must be disabled")
    names=[re.sub(r"[-_.]+","-",d.metadata["Name"].lower()) for d in distributions]
    if len(names)!=len(set(names)) or not set(names)<={"pip","setuptools","wheel"} or "pip" not in names:
        raise ValueError("fresh environment must contain only bootstrap packaging tools")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle",type=pathlib.Path)
    p.add_argument("--constraints",type=pathlib.Path,required=True)
    a=p.parse_args()
    try:
        require_fresh_environment(sys.prefix,sys.base_prefix,sys.version_info,metadata.distributions())
    except (ValueError,OSError,KeyError,AttributeError) as e:
        p.error(str(e))
    manifest,paths=checked_files(a.bundle)
    args=[sys.executable,"-I","-m","pip","--disable-pip-version-check","--no-input","install","--only-binary=:all:",
          "-c",str(a.constraints.resolve()),*map(str,paths)]
    subprocess.run(args,check=True,stdout=sys.stderr)
    subprocess.run([sys.executable,"-I","-m","pip","check"],check=True,stdout=sys.stderr)
    print(json.dumps({"schema":SCHEMA,"commit":manifest["commit"],"wheels":manifest["wheels"],
                      "pip_install_invocations":1,"scope":"local wheel identities verified; dependency index permitted"}))
if __name__=="__main__":main()

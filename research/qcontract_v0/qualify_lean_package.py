"""Verify and package the internally qualified Linux checker, not a public release."""
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import tempfile
import gzip

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    directory, report, output = map(Path, sys.argv[1:])
    directory = directory.resolve(strict=True)
    required = {"qcontract-verify", "lean_acceptance_cli.py", "LICENSE-project", "README.md"}
    assert {p.name for p in directory.iterdir()} == required | {"SHA256SUMS"}
    hashes = {}
    for line in (directory/"SHA256SUMS").read_text().splitlines():
        h, name = line.split("  ", 1)
        assert name in required and name not in hashes
        assert digest(directory/name) == h
        hashes[name] = h
    assert set(hashes) == required
    assert platform.system() == "Linux" and platform.machine() == "x86_64"
    # The checker hash was observed on the previous qualified head. A mismatch
    # is a reproducibility finding, not an excuse to silently update the pin.
    previous = "bc76babf1e9faa005fff0914b505747a53c217ccff9f7ec39888b13cb7e03a73"
    assert hashes["qcontract-verify"] == previous, hashes["qcontract-verify"]
    info = {"schema":"qcontract-independent-verifier-internal-v1",
            "checker_origin":"230b892b4ea757086b27a3769e4bcd1a39d1a466",
            "maintained_source_manifest_sha256":digest(Path("research/qcontract_lean/maintained-source.json")),
            "interface":"qcontract-independent-verifier/v1",
            "launcher_source":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
            "lean_toolchain":"leanprover/lean4:v4.32.2",
            "platform":"linux-x86_64",
            "core_wheel_sha256":"0804fe690587a3bbd13c506bc251202a8ce4677ca2f90e6ed7e81df8f6f05a26",
            "files":hashes,"public_distribution_approved":False,
            "limitations":"Hash agreement across observed CI builds, not universal reproducible builds or redistribution clearance."}
    report.write_text(json.dumps(info,indent=2,sort_keys=True)+"\n")
    # Stable ordering, metadata and gzip timestamp for the same inputs.
    def pack(dest):
        with dest.open("wb") as raw, gzip.GzipFile(filename="",fileobj=raw,mode="wb",mtime=0) as gz, tarfile.open(fileobj=gz,mode="w",format=tarfile.USTAR_FORMAT) as tar:
            for name in sorted(required|{"SHA256SUMS","manifest.json"}):
                p=report if name=="manifest.json" else directory/name
                ti=tarfile.TarInfo(name)
                ti.size=p.stat().st_size
                ti.mode=0o755 if name=="qcontract-verify" else 0o644
                ti.mtime=0
                with p.open("rb") as f:tar.addfile(ti,f)
    pack(output)
    with tempfile.TemporaryDirectory() as d:
        second=Path(d)/"repeat.tar.gz"
        pack(second)
        assert digest(output)==digest(second)
        with tarfile.open(output,"r:gz") as tar:
            assert set(tar.getnames())==required|{"SHA256SUMS","manifest.json"}
            for name in required:
                f=tar.extractfile(name)
                assert f is not None and hashlib.sha256(f.read()).hexdigest()==hashes[name]
    print(json.dumps({"archive_sha256":digest(output),"binary_sha256":hashes["qcontract-verify"],"archive_repeated_identically":True,"file_checks":len(hashes)}))
if __name__=="__main__":main()

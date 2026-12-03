"""Offline Alpha matrix gate for trusted GitHub Actions artifact ZIPs.

Read only, no installation or execution of artifact code. Hashes establish
integrity, not authenticity, and OSV results are scoped advisory snapshots.
"""
import argparse
import base64
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile
import stat

PREFIXES = ("qcontract_native_alpha_local-", "qcontract_p02_native_local-",
            "qcontract_p02_core_local-")
PLATFORMS = {"Linux", "macOS", "Windows"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inventory(z):
    names=z.namelist()
    require(len(names)==len(set(names)), 'duplicate archive members')
    canonical=set()
    for info in z.infolist():
        n=info.filename
        path=n[:-1] if info.is_dir() else n
        parts=path.split('/')
        require(bool(path) and all(p not in ('','.','..') for p in parts)
                and '\\' not in n and ':' not in n and '\x00' not in info.orig_filename
                and all(p==p.rstrip(' .') for p in parts), 'unsafe archive path')
        key=path.casefold()
        require(key not in canonical,'ambiguous archive path')
        canonical.add(key)
        mode=stat.S_IFMT(info.external_attr>>16) if info.create_system==3 else 0
        require(mode in (0,stat.S_IFDIR if info.is_dir() else stat.S_IFREG),'unsupported archive member type')
    return set(names)


def read(z, name, cap=64 * 1024 * 1024):
    require(z.getinfo(name).file_size <= cap, "member size cap: " + name)
    return z.read(name)


def wheel_record(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = inventory(z)
        records = [n for n in names if n.endswith(".dist-info/RECORD")]
        require(len(records) == 1, "wheel RECORD count")
        record = records[0]
        rows = list(csv.reader(io.StringIO(read(z, record).decode("utf-8"))))
        require(all(len(r) == 3 for r in rows), "malformed RECORD")
        require(len(rows) == len(names) and {r[0] for r in rows} == names,
                "RECORD coverage")
        for name, sha, size in rows:
            if name == record:
                require(sha == size == "", "RECORD self entry")
            else:
                data = read(z, name)
                want = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode("ascii")
                require(sha == "sha256=" + want and size == str(len(data)),
                        "RECORD mismatch: " + name)
        return len(rows)


LOCAL_PYTHON = {"qcontract-p02-native-local", "qcontract-native-alpha-local", "qcontract-p02-core-local"}

def package_key(row, ecosystem):
    name = row["name"]
    if ecosystem == "PyPI":
        name = re.sub(r"[-_.]+", "-", name).lower()
    return (ecosystem, name, row["version"])

def keys(rows, ecosystem):
    result = {package_key(row, ecosystem) for row in rows}
    require(len(result) == len(rows), "duplicate inventory component")
    return result

def advisory_keys(report):
    result = {package_key(row, row["ecosystem"]) for row in report["rows"]}
    require(len(result) == len(report["rows"]), "duplicate advisory query")
    return result

def component_evidence(load, commit, wheels, notices):
    inv = load("component-inventory.json")
    core = load("osv-audit.json")
    extra = load("optional-osv-audit.json")
    installed = load("v0-core-components.json")
    require(inv["schema"] == "qcontract.component-inventory/v1" and inv["commit"] == commit
            and inv["wheel_hashes"] == wheels, "component inventory identity")
    require(installed["schema"] == "qcontract.python-components/v1" and
            installed["components"] == inv["python"], "installed core inventory mismatch")
    py = keys(inv["python"], "PyPI")
    ex = keys(extra["components"], "PyPI")
    require(py <= ex, "optional install lost core component")
    local = {x for x in py if x[1] in LOCAL_PYTHON}
    require({x[1] for x in local} == LOCAL_PYTHON, "local Python component closure")
    rust = keys(inv["rust"], "crates.io")
    public = keys([r for r in inv["rust"] if r["source"] ==
                   "registry+https://github.com/rust-lang/crates.io-index"], "crates.io")
    root = inv["cargo_resolution"]["root"]
    local_rust = [r for r in inv["rust"] if r["source"] is None]
    require(len(local_rust) == 1 and local_rust[0]["id"] == root and
            len(rust - public) == 1 and local_rust[0]["name"] == "qcontract-native-alpha-local",
            "unknown Cargo component or root")
    nodes = inv["cargo_resolution"]["nodes"]
    ids = {r["id"] for r in inv["rust"]}
    require(len(ids) == len(inv["rust"]) == len(nodes) and {n["id"] for n in nodes} == ids
            and all(set(n["dependencies"]) <= ids for n in nodes), "Cargo graph coverage")
    require(advisory_keys(core) == (py - local) | public, "core OSV component coverage")
    require(advisory_keys(extra) == ex - local, "optional OSV component coverage")
    require({tuple(r) for r in core["local_not_queried"]} == local | (rust - public),
            "local exclusions mismatch")
    require(notices["schema"] == "qcontract.cargo-notices/v1" and
            keys(notices["packages"], "crates.io") == public, "Cargo notices coverage")
    require(all(row["license"] and row["files"] and
                all(re.fullmatch(r"[0-9a-f]{64}", f["sha256"]) for f in row["files"])
                for row in notices["packages"]), "Cargo notice metadata")
    license_gaps = sorted(r["name"] for r in extra["components"]
                          if not (r["license_expression"] or r["license"]))
    no_declared_files = sorted(r["name"] for r in extra["components"] if not r["license_files"])
    return {"core_python_components": len(py), "optional_python_components": len(ex),
            "locked_cargo_components": len(rust), "public_cargo_notices": len(public),
            "core_osv_query_coverage": "exact", "optional_osv_query_coverage": "exact",
            "missing_python_license_declarations": license_gaps,
            "python_without_declared_license_files": no_declared_files,
            "scope": "reconciled metadata and locked resolution; not target-linked SBOM, license clearance or provenance signature"}

def inspect(path, commit):
    path = Path(path)
    require(path.stat().st_size <= 128 * 1024 * 1024, "artifact size cap")
    with zipfile.ZipFile(path) as z:
        inventory(z)
        def load(name):
            return json.loads(read(z, name, 16 * 1024 * 1024))
        m = load("bundle/manifest.json")
        require(m["schema"] == "qcontract.local-wheel-bundle/v1" and m["commit"] == commit, "manifest identity")
        os_name = m["platform"].split("-", 1)[0]
        require(os_name in PLATFORMS and m["python"].startswith("3.12."), "unsupported matrix platform")
        wheels = m["wheels"]
        require(len(wheels) == 3, "three wheel entries required")
        hashes, records = {}, 0
        notices = load("cargo-notices.json")
        for row in wheels:
            name = row["file"]
            require(re.fullmatch(r"[A-Za-z0-9_.+-]+\.whl", name), "wheel name")
            kind = next((p for p in PREFIXES if name.startswith(p)), None)
            require(kind is not None and kind not in hashes, "unexpected wheel set")
            raw = read(z, "bundle/" + name)
            require(digest(raw) == row["sha256"], "bundle wheel hash")
            hashes[kind] = digest(raw)
            records += wheel_record(raw)
            if kind == PREFIXES[0]:
                with zipfile.ZipFile(io.BytesIO(raw)) as wheel:
                    entries = [n for n in wheel.namelist() if n.endswith(".dist-info/licenses/THIRD_PARTY_NOTICES.txt")]
                    require(len(entries) == 1 and digest(read(wheel, entries[0])) == notices["notices_sha256"], "native notice hash")
            else:
                require(name.endswith("-py3-none-any.whl"), "pure wheel tag")
        require(set(hashes) == set(PREFIXES), "wheel set incomplete")
        require({n for n in z.namelist() if n.startswith("bundle/") and n.endswith(".whl")} == {"bundle/" + r["file"] for r in wheels}, "extra bundle wheel")
        advisory_counts = {}
        for report in ("osv-audit.json", "optional-osv-audit.json"):
            d = load(report)
            require(d["commit"] == commit and d["wheel_hashes"] == wheels, "advisory identity")
            require(d["status"] == "no-known-advisories-in-scope" and not d["unknown_not_queried"] and d["rows"] and not any(r["advisories"] for r in d["rows"]), "advisory gate")
            advisory_counts[report] = len(d["rows"])
        components = component_evidence(load, commit, wheels, notices)
        parity = load("v0-application-bridge-parity.json")
        rows = parity["results"]
        require(parity["applications"] == parity["matched"] == len(rows) == 25 and parity["expected_cases"] == 157, "application counts")
        require(len({r["application"] for r in rows}) == 25 and sum(r["expected_cases"] for r in rows) == 157 and all(r["status"] == "matched" and r["observed_cases"] == r["expected_cases"] and r["preparations"] for r in rows), "application parity")
        native = load("v0-native-no-qiskit.json")
        require(native["families"] == 10 and native["qiskit_installed"] is False and native["zero_quota"] == 10 and native["invalid_reference"] == 2, "native qualification")
        require(len(native["identity"]) == 10 and all(r["status"] == "PASS" for r in native["identity"]), "native identity verdicts")
        return {"platform": os_name, "artifact_sha256": digest(path.read_bytes()), "wheel_hashes": hashes, "record_rows": records, "advisory_counts": advisory_counts, "component_evidence": components, "application_cases": 157, "applications": rows}


def audit(paths, commit):
    require(re.fullmatch(r"[0-9a-f]{40}", commit), "expected commit SHA")
    require(len(paths) == 3, "three platform artifacts required")
    rows = [inspect(p, commit) for p in paths]
    require({r["platform"] for r in rows} == PLATFORMS, "matrix coverage")
    errors = []
    for prefix in PREFIXES[1:]:
        if len({r["wheel_hashes"][prefix] for r in rows}) != 1:
            errors.append("pure wheel hashes differ: " + prefix)
    if any(r["applications"] != rows[0]["applications"] for r in rows[1:]):
        errors.append("application preparation evidence differs across platforms")
    for r in rows:
        del r["applications"]
    return {"commit": commit, "status": "review-required" if errors else "passed", "errors": errors, "platforms": rows, "scope": "trusted artifact integrity, pure Python wheel identity, scoped qualification; not native build reproducibility or release authorization"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--archive-kind", choices=("provided-zip", "repacked-directory"), default="provided-zip")
    parser.add_argument("artifacts", nargs=3)
    args = parser.parse_args()
    result = audit(args.artifacts, args.commit)
    result["archive_digest_scope"] = args.archive_kind
    print(json.dumps(result, indent=2))
    if result["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()

"""Audit exact optional Python runtime resolution in a separate fresh venv.

No test/build dependencies are included beyond bootstrapped pip. Only
explicitly recognized public package names are sent to OSV. This is not
a legal review, hash-locked dependency graph or security certification.
"""
import datetime,json,os,pathlib,subprocess,sys,tempfile,venv
from audit_osv import audit,normal,PUBLIC_PYTHON,LOCAL_PYTHON,URL
from install_bundle import checked_files

PUBLIC_INTEROP = {"qiskit","qiskit-qasm3-import","openqasm3","antlr4-python3-runtime",
                  "dill","rustworkx","scipy","stevedore","symengine","sympy","mpmath",
                  "python-dateutil","six"}
ROOT = pathlib.Path(__file__).resolve().parents[2]

def main():
    root=pathlib.Path(sys.argv[1]).resolve()
    manifest,paths=checked_files(root/"bundle")
    result={"schema":"qcontract.optional-extras-audit/v1","commit":manifest["commit"],
            "wheel_hashes":manifest["wheels"],"source":URL,
            "checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "scope":"fresh installed Python core + qiskit and interop extras; advisory IDs and metadata declarations only"}
    try:
        with tempfile.TemporaryDirectory() as td:
            venv.EnvBuilder(with_pip=True,system_site_packages=False).create(td)
            exe=pathlib.Path(td)/("Scripts/python.exe" if os.name=="nt" else "bin/python")
            def run(*args):
                subprocess.run([str(exe),*args],check=True,stdout=sys.stderr,timeout=600)
            run("-m","pip","--disable-pip-version-check","--no-input","install","--only-binary=:all:","--no-deps","pip==26.3")
            extras=[]
            for path in paths:
                suffix="[qiskit]" if path.name.startswith("qcontract_p02_native_local-") else ("[interop]" if path.name.startswith("qcontract_p02_core_local-") else "")
                extras.append(str(path)+suffix)
            run("-m","pip","--disable-pip-version-check","--no-input","install",
                "--only-binary=:all:","-c",str(ROOT/"constraints/linux-py312.txt"),
                "--report",str(root/"optional-install-report.json"),*extras)
            run("-m","pip","check")
            raw=subprocess.check_output([str(exe),"-I",str(ROOT/"research/qcontract_v0/inventory_bundle.py")],timeout=60)
            components=json.loads(raw)["components"]
            result["components"]=components
            names={normal(p["name"]) for p in components}
            if not LOCAL_PYTHON<=names or not {"qiskit","qiskit-qasm3-import","openqasm3","antlr4-python3-runtime"}<=names:
                raise ValueError("optional runtime inventory incomplete")
            public=[];unknown=[]
            for p in components:
                name=normal(p["name"]);key=("PyPI",name,p["version"])
                if name in LOCAL_PYTHON:continue
                if name in PUBLIC_PYTHON|PUBLIC_INTEROP:public.append(key)
                else:unknown.append(key)
            result["unknown_not_queried"]=sorted(unknown)
            result["rows"]=audit(sorted(set(public)))
            result["status"]="review-required" if unknown or any(r["advisories"] for r in result["rows"]) else "no-known-advisories-in-scope"
    except Exception as exc:
        result["status"]="audit-incomplete";result["error_type"]=type(exc).__name__
        print(str(exc),file=sys.stderr)
    print(json.dumps(result,indent=2))
    if result["status"]!="no-known-advisories-in-scope":raise SystemExit(1)

if __name__=="__main__":
    main()

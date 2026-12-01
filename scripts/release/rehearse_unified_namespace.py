"""P02 local-only namespace rehearsal; never writes to canonical sources or uploads."""
import ast
import hashlib
import json
import os
from pathlib import Path
import shutil
import runpy
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
OLD = "qcontract_v0_preview"
NATIVE = "_qcontract_native_api"


def run(*args, **kwargs):
    return subprocess.run([str(x) for x in args], check=True, **kwargs)


def edit(path, old, new, count=None):
    source = path.read_text(encoding="utf-8")
    if count is not None and source.count(old) != count:
        raise ValueError((str(path), old, source.count(old)))
    path.write_bytes(source.replace(old, new).encode("utf-8"))


def build(project, out):
    run(sys.executable, "-m", "pip", "wheel", "--no-deps",
        "--no-build-isolation", "--wheel-dir", out, project,
        env=dict(os.environ, SOURCE_DATE_EPOCH="1700000000"))
    wheels = list(out.glob("*.whl"))
    if len(wheels) != 1:
        raise ValueError(wheels)
    wheel = wheels[0]
    assert wheel.name.endswith('-py3-none-any.whl')
    runpy.run_path(str(ROOT / 'research/native_contract_engine/alpha/wheel_normalization.py'))['canonical_python_zip'](wheel)
    return wheel


def stage_core(dest):
    source = ROOT / "packages/qcontract-core"
    shutil.copytree(source, dest, ignore=shutil.ignore_patterns(
        "__pycache__", "*.egg-info", "build", "dist"))
    pkg = dest / "src" / OLD
    pkg.rename(dest / "src/qcontract")
    pkg = dest / "src/qcontract"
    for p in pkg.rglob("*.py"):
        p.write_bytes(p.read_text(encoding="utf-8").encode("utf-8"))
    edit(dest / "pyproject.toml", OLD, "qcontract")
    edit(dest / "pyproject.toml", "qcontract-v0-preview-local", "qcontract-p02-core-local", 1)
    edit(dest / "pyproject.toml", "qcontract-preview", "qcontract", 1)
    edit(pkg / "bridge.py", "from qcontract import ", "from " + NATIVE + " import ", 2)
    edit(pkg / "bridge.py", "import qcontract as q", "import " + NATIVE + " as q", 1)
    edit(pkg / "preview.py", 'find_spec("qcontract")', 'find_spec("' + NATIVE + '")', 1)
    exports = json.loads((ROOT / "docs/qcontract/v0-api-baseline.json").read_text(encoding="utf-8"))["core"]["exports"]
    init = pkg / "__init__.py"
    init.write_bytes((init.read_text(encoding="utf-8") + "\n__all__ = " + repr(exports) + "\n").encode("utf-8"))
    # The worker subprocess must invoke its relocated module, not a second SDK.
    # Only explicit old module references are renamed; qcontract.* wire schemas
    # are not touched.
    for p in pkg.rglob("*.py"):
        if OLD in p.read_text(encoding="utf-8"):
            edit(p, OLD, "qcontract")
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and not node.level and node.module == OLD:
                raise ValueError(("old import", p))
            if isinstance(node, ast.Import) and any(a.name == OLD for a in node.names):
                raise ValueError(("old import", p))


def stage_native(dest):
    run(sys.executable, ROOT / "research/native_contract_engine/stage_alpha.py", dest,
        stdout=subprocess.DEVNULL)
    (dest / "src/qcontract").rename(dest / "src" / NATIVE)
    project = dest / "pyproject.toml"
    edit(project, "qcontract-alpha-local", "qcontract-p02-native-local", 1)
    edit(project, 'include = ["qcontract*"]', 'include = ["' + NATIVE + '*"]', 1)
    edit(project, '\nqcontract = [', '\n' + NATIVE + ' = [', 1)
    # Native runtime uses relative imports; reject an accidental public-root
    # dependency rather than guessing a translation.
    for p in (dest / "src" / NATIVE).rglob("*.py"):
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and not node.level and (node.module or "").split(".")[0] == "qcontract":
                raise ValueError(("absolute native root import", p))
            if isinstance(node, ast.Import) and any(a.name.split(".")[0] == "qcontract" for a in node.names):
                raise ValueError(("absolute native root import", p))


def wheel_files(wheel):
    with zipfile.ZipFile(wheel) as z:
        assert z.testzip() is None
        return {n for n in z.namelist() if not n.endswith("/") and ".dist-info/" not in n}


def interpreter(venv):
    return venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


SMOKE = """
import importlib, importlib.util, json, sys
q = importlib.import_module(sys.argv[1])
native = sys.argv[2]
intent = q.ContractIR(2, (q.state_eigen("X correlation", observable=q.Observable.from_label("XX")),))
program = q.Circuit(2).h(0).cx(0, 1).snapshot()
mutant = q.Circuit(2).h(0).cx(0, 1).z(0).snapshot()
result = [q.verify(program, intent)[0].status, q.verify(mutant, intent)[0].status,
          q.verify(program, intent, max_work=1)[0].status]
assert result == ["PASS", "FAIL", "INCONCLUSIVE"], result
assert type(program) is q.ProgramIR
assert type(intent) is q.ContractIR
assert type(q.Observable.from_label("XX")) is q.Observable
assert importlib.util.find_spec(native) is None
assert importlib.util.find_spec("numpy") is None
assert importlib.util.find_spec("qiskit") is None
try:
    q.verify(program, intent, engine="native")
except RuntimeError as exc:
    assert "native profile" in str(exc)
else:
    raise AssertionError("missing native profile did not fail closed")
print(json.dumps({"program": program.digest, "contract": intent.digest, "statuses": result}, sort_keys=True))
"""


def smoke(exe, name, native):
    return json.loads(run(exe, "-I", "-c", SMOKE, name, native,
                          capture_output=True, text=True).stdout)


API_PARITY = """
import hashlib, importlib, inspect, json, sys
q = importlib.import_module(sys.argv[1])
exports = json.loads(sys.argv[2])
report = importlib.import_module(sys.argv[1] + ".portable_report")
if sys.argv[1] == "qcontract":
    assert q.__all__ == exports
    assert not any(hasattr(q, name) for name in ("Pauli", "Plan", "Prepared", "_prepare_packed"))
    ns = {}
    exec("from qcontract import *", ns)
    assert set(ns) - {"__builtins__"} == set(exports)
signatures = {name: str(inspect.signature(getattr(q, name))) for name in exports}
p = q.Circuit(2).h(0).cx(0,1).snapshot()
bad = q.Circuit(2).h(0).cx(0,1).z(0).snapshot()
t = q.Circuit(2).t(0).snapshot()
c = q.ContractIR(2, (q.state_eigen("phase", observable=q.Observable.from_label("XX")),))
rows = []
for program, budget in ((p, 100), (bad, 100), (p, 1), (t, 100)):
    raw = report.make_report(program,c,max_work=budget)
    checked = report.check_report(program,c,raw)
    rows.append({"producer":json.loads(raw)["rows"][0]["status"],
                 "checker":checked.status, "digest":hashlib.sha256(raw).hexdigest()})
    assert report.check_report(program,c,raw+b" ").status == "invalid"
raw = report.make_report(p,c,max_work=100)
def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")
mutations = [
    ("program", "0"*64), ("contract","0"*64), ("width",3),
    ("schema","unknown"), ("max_work",True), ("evidence_work",0),
]
for key,value in mutations:
    obj=json.loads(raw)
    obj[key]=value
    assert report.check_report(p,c,canonical(obj)).status=="invalid", key
for key,value in (("name","different"),("status","FAIL"),("quota",0),
                  ("logical_work",999999),("image",[0,0,0]),("route","unsupported")):
    obj=json.loads(raw)
    obj["rows"][0][key]=value
    assert report.check_report(p,c,canonical(obj)).status=="invalid", key
assert report.check_report(bad,c,raw).status=="invalid"
assert report.check_report(p,c,b'{"rows":[],"rows":[]}').status=="invalid"
assert report.check_report(p,c,b'not-json').status=="invalid"
assert report.check_report(p,c,raw,max_work=1).status=="partial"
assert [r["producer"] for r in rows] == ["PASS","FAIL","INCONCLUSIVE","UNSUPPORTED"]
assert [r["checker"] for r in rows] == ["valid","valid","partial","partial"]
print(json.dumps({"exports":exports,"signatures":signatures,"reports":rows,"adversarial_controls":16},sort_keys=True))
"""


def api_parity(exe, name):
    exports = json.loads((ROOT / "docs/qcontract/v0-api-baseline.json").read_text(encoding="utf-8"))["core"]["exports"]
    return json.loads(run(exe, "-I", "-c", API_PARITY, name, json.dumps(exports), capture_output=True, text=True).stdout)


def main():
    with tempfile.TemporaryDirectory(prefix="qcontract-p02-") as tmp:
        work = Path(tmp)
        old, core, native = work / "old", work / "core", work / "native"
        stage_core(core)
        stage_native(native)
        # Build the unchanged baseline from a copy too.
        shutil.copytree(ROOT / "packages/qcontract-core", old,
                        ignore=shutil.ignore_patterns("__pycache__", "*.egg-info", "build", "dist"))
        old_w = build(old, work / "old-wheel")
        core_w = build(core, work / "core-wheel")
        native_w = build(native, work / "native-wheel")
        core_files, native_files = wheel_files(core_w), wheel_files(native_w)
        assert core_files and native_files
        assert all(p.startswith("qcontract/") for p in core_files), sorted(core_files)
        assert all(p.startswith(NATIVE + "/") for p in native_files), sorted(native_files)
        assert not core_files & native_files
        for name, wheel in (("baseline", old_w), ("candidate", core_w)):
            env = work / name
            run(sys.executable, "-m", "venv", env)
            exe = interpreter(env)
            run(exe, "-m", "pip", "install", "--no-index", "--no-deps", wheel)
            run(exe, "-m", "pip", "check")
        baseline = smoke(interpreter(work / "baseline"), OLD, "qcontract")
        candidate = smoke(interpreter(work / "candidate"), "qcontract", NATIVE)
        assert baseline == candidate, (baseline, candidate)
        old_api = api_parity(interpreter(work / "baseline"), OLD)
        new_api = api_parity(interpreter(work / "candidate"), "qcontract")
        # inspect.signature may display module names for annotated types.
        def normalized(api, module):
            return {**api,"signatures":{k:v.replace(module+".","qcontract.") for k,v in api["signatures"].items()}}
        assert normalized(old_api, OLD) == normalized(new_api, "qcontract"), "public API/evidence parity"
        (ROOT / "p02-api-parity.json").write_text(json.dumps(new_api, indent=2), encoding="utf-8")

        cli = work / "candidate" / ("Scripts/qcontract.exe" if os.name == "nt" else "bin/qcontract")
        capabilities = json.loads(run(cli, "describe", capture_output=True, text=True).stdout)
        assert capabilities["profile"] == "core-only-clifford"
        print(json.dumps({"status": "passed", "core_parity": candidate,
                          "native_file_overlap": 0, "native_execution_tested": False,
                          "cli": "qcontract", "wheel_sha256": {
                              w.name: hashlib.sha256(w.read_bytes()).hexdigest()
                              for w in (old_w, core_w, native_w)},
                          "scope": "temporary wheels, core-only execution and native file ownership; no release"}))


if __name__ == "__main__":
    main()

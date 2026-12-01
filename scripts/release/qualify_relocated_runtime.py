"""Post-qualification P02 runtime and install lifecycle rehearsal; no release."""
import base64
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

from qualify_p02_installed_coverage import core_controls, ffi_controls
from rehearse_unified_namespace import (
    ROOT, OLD, NATIVE, stage_core, stage_native, build, interpreter, run, smoke,
)


def audit_record(wheel):
    with zipfile.ZipFile(wheel) as z:
        names = z.namelist()
        assert len(names) == len(set(names)) and z.testzip() is None
        records = [n for n in names if n.endswith(".dist-info/RECORD")]
        assert len(records) == 1
        rows = list(csv.reader(io.StringIO(z.read(records[0]).decode())))
        assert len(rows) == len({row[0] for row in rows})
        assert {row[0] for row in rows} == {n for n in names if not n.endswith("/")}
        for name, digest, size in rows:
            assert not name.startswith("/") and ".." not in name.split("/")
            if name == records[0]:
                assert not digest and not size
                continue
            raw = z.read(name)
            expected = base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).decode().rstrip("=")
            assert digest == "sha256=" + expected and int(size) == len(raw), name
        return len(rows)


def relocate_test(src):
    # Explicitly relocate the existing test imports, not their predicates or
    # expected outcomes. Native alias is local to the test script, not the SDK.
    src = re.sub(r"(?m)^([ \t]*)import qcontract$", r"\1import " + NATIVE + " as qcontract", src)
    src = re.sub(r"(?m)^([ \t]*)from qcontract import ", r"\1from " + NATIVE + " import ", src)
    src = re.sub(r"(?m)^([ \t]*)import qcontract_v0_preview$", r"\1import qcontract as qcontract_v0_preview", src)
    src = src.replace("from qcontract_v0_preview.", "from qcontract.")
    src = src.replace("from research.qcontract_v0.", "from qcontract.")
    src = src.replace("from research.qcontract_v0 import ", "from qcontract import ")
    return src


def stage_tests(root):
    folder = root / "docs/qcontract/applications"
    folder.mkdir(parents=True)
    for name in ("communication.py", "logic_and_models.py", "fourier_search.py",
                 "arithmetic_and_qec.py", "advanced_workloads.py", "finite_error_audit.py"):
        src = ROOT / "docs/qcontract/applications" / name
        (folder / name).write_text(relocate_test(src.read_text(encoding="utf-8")), encoding="utf-8")
    scripts = root / "research/qcontract_v0"
    scripts.mkdir(parents=True)
    for name in ("qualify_domains.py", "qualify_application_migration.py"):
        src = ROOT / "research/qcontract_v0" / name
        (scripts / name).write_text(relocate_test(src.read_text(encoding="utf-8")), encoding="utf-8")
    return scripts


def capture(exe, script, *args):
    return json.loads(run(exe, "-I", script, *args, capture_output=True, text=True).stdout)


NATIVE_SMOKE = """
import importlib.util, json
import qcontract as q
p = q.Circuit(2).h(0).cx(0,1).snapshot()
c = q.ContractIR(2,(q.state_eigen("correlation", observable=q.Observable.from_label("XX")),))
bad = q.Circuit(2).h(0).cx(0,1).z(0).snapshot()
results = [q.verify(p,c,engine="native")[0].status,
           q.verify(bad,c,engine="native")[0].status,
           q.verify(p,c,engine="native",max_work=1)[0].status]
assert results == ["PASS","FAIL","INCONCLUSIVE"], results
assert type(p) is q.ProgramIR and type(c) is q.ContractIR
assert importlib.util.find_spec("qcontract_v0_preview") is None
print(json.dumps(results))
"""


def main():
    qualified = ROOT / "qcontract-qualification"
    baseline = interpreter(qualified / "venv")
    extension, = (qualified / "native").glob("*.whl")
    with tempfile.TemporaryDirectory(prefix="qcontract-p02-runtime-") as tmp:
        work = Path(tmp)
        core, native = work / "core", work / "native"
        stage_core(core)
        stage_native(native)
        cw = build(core, work / "core-wheel")
        nw = build(native, work / "native-wheel")
        records = {w.name: audit_record(w) for w in (cw,nw,extension)}
        # Rebuild from fresh staging roots, not an existing build directory.
        stage_core(work / "core-rebuild")
        stage_native(work / "native-rebuild")
        rebuilt = (build(work / "core-rebuild", work / "core-rebuild-wheel"),
                   build(work / "native-rebuild", work / "native-rebuild-wheel"))
        for original, repeat in zip((cw,nw), rebuilt, strict=True):
            assert original.name == repeat.name and original.read_bytes() == repeat.read_bytes(), original.name
        shutil.copyfile(ROOT / "p02-api-parity.json", qualified / "p02-api-parity.json")
        scripts = stage_tests(work)
        env = work / "venv"
        run(sys.executable, "-m", "venv", env)
        exe = interpreter(env)
        run(exe, "-m", "pip", "install", "--no-index", "--no-deps", cw)
        before = smoke(exe, "qcontract", NATIVE)
        core_evidence = core_controls(exe, interpreter(qualified/"core-first-use-venv"))
        run(exe, "-m", "pip", "install", "--only-binary=:all:", "-c",
            ROOT / "constraints/linux-py312.txt", extension, nw)
        run(exe, "-m", "pip", "check")
        ffi_evidence = ffi_controls(exe)
        domains_without_qiskit = capture(exe, scripts / "qualify_domains.py")

        run(exe, "-m", "pip", "install", "--only-binary=:all:", "-c",
            ROOT / "constraints/linux-py312.txt", extension, str(nw) + "[qiskit]")
        run(exe, "-m", "pip", "check")
        native_status = json.loads(run(exe, "-I", "-c", NATIVE_SMOKE, capture_output=True, text=True).stdout)
        domains = capture(exe, scripts / "qualify_domains.py")
        expected_domains = capture(baseline, ROOT / "research/qcontract_v0/qualify_domains.py")
        assert domains == expected_domains == domains_without_qiskit, "ten-family report parity, with and without Qiskit"
        apps = capture(exe, scripts / "qualify_application_migration.py", qualified)
        expected_apps = json.loads((qualified / "v0-application-bridge-parity.json").read_text(encoding="utf-8"))
        assert apps == expected_apps, "application and preparation report parity"
        assert apps["matched"] == 25 and apps["expected_cases"] == 157
        run(exe, "-m", "pip", "uninstall", "-y", "qcontract-p02-core-local")
        run(exe, "-I", "-c", "import importlib.util as u; import " + NATIVE + "; assert u.find_spec('qcontract') is None")
        run(exe, "-m", "pip", "install", "--no-index", "--no-deps", cw)
        assert json.loads(run(exe, "-I", "-c", NATIVE_SMOKE, capture_output=True, text=True).stdout) == native_status
        run(exe, "-m", "pip", "uninstall", "-y", "qcontract-p02-native-local",
            "qcontract-native-alpha-local", "numpy", "qiskit")
        run(exe, "-I", "-c", "import importlib.util as u; assert u.find_spec('" + NATIVE + "') is None")
        after = smoke(exe, "qcontract", NATIVE)
        assert before == after
        report = {"status":"passed","native_status":native_status,"domains":domains,
                  "applications":apps,"record_entries":records,
                  "core_after_native_uninstall":after,
                  "core_uninstall_preserves_native":True,"pure_wheel_clean_rebuilds":2,
                  "installed_core_controls":core_evidence,"ffi_controls":ffi_evidence,
                  "native_without_qiskit":domains_without_qiskit,
                  "scope":"temporary relocated wheels, existing ten-family and 25-application preparation parity; no public release"}
        (qualified / "p02-relocated-runtime.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
        # Preserve the exact tested bytes, separate from the original Alpha bundle.
        bundle = qualified / "p02-candidate-bundle"
        bundle.mkdir(exist_ok=False)
        wheels = []
        for wheel in (cw,nw,extension):
            target = bundle / wheel.name
            shutil.copyfile(wheel,target)
            wheels.append({"file":wheel.name,"sha256":hashlib.sha256(target.read_bytes()).hexdigest(),
                           "record_entries":records[wheel.name]})
        manifest = {"schema":"qcontract.p02-local-candidate/v1",
                    "commit":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                    "wheels":wheels,"public_release_authorized":False,
                    "scope":"experimentally relocated wheels, not a released distribution"}
        (bundle/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")

        print(json.dumps({"status":"passed","families":domains["families"],"applications":apps["matched"],
                          "cases":apps["expected_cases"],"record_entries":records}))


if __name__ == "__main__":
    main()

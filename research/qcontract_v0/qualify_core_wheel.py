"""Shared installed-wheel qualification used by both core build routes.

Do not install the historical SDK or optional interoperability dependencies.
Each workflow keeps its independent build, artifact and status check.
"""
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parents[2]

def executable():
    return ROOT / "preview-venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")

def run(*args, **kwargs):
    subprocess.run([str(executable()), *map(str, args)], cwd=ROOT, check=True, **kwargs)

def install():
    venv.EnvBuilder(with_pip=True, system_site_packages=False).create(ROOT / "preview-venv")
    wheel, = (ROOT / "preview-wheel").glob("*.whl")
    # Audit original RECORD before modifying ZIP metadata, and re-audit after.
    lab=ROOT/"research/native_contract_engine"
    with (ROOT/"preview-original-record-audit.json").open("w",encoding="utf-8") as out:
        subprocess.run([sys.executable,str(lab/"wheel_audit10.py"),str(wheel.parent)],check=True,stdout=out)
    subprocess.run([sys.executable,str(lab/"alpha/wheel_normalization.py"),str(wheel)],check=True)
    run("-m", "pip", "install", "--no-deps", wheel)
    run("-m", "pip", "check")
    with (ROOT / "preview-result.json").open("w", encoding="utf-8") as out:
        run("-I", ROOT / "research/qcontract_v0/qualify_preview.py", stdout=out)

def session():
    run("-I", ROOT / "experiments/next_session_acceptance.py")

def projects():
    run("-m", "pip", "install", "pytest==8.3.5")
    run("-I", "-m", "pytest", "--import-mode=importlib", "-q",
        "docs/qcontract/preview_examples", "--junitxml=preview-projects.xml")

def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("install", "projects", "docs", "session"):
        raise SystemExit("usage: qualify_core_wheel.py install|projects|docs|session")
    if sys.argv[1] == "install":
        install()
    elif sys.argv[1] == "projects":
        projects()
    elif sys.argv[1] == "session":
        session()
    else:
        run("-I", ROOT / "research/qcontract_v0/check_installed_docs.py")
        with (ROOT / "preview-first-use.json").open("w",encoding="utf-8") as out:
            run("-I", ROOT / "research/qcontract_v0/qualify_first_use.py",stdout=out)

if __name__ == "__main__":
    main()

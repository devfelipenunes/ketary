"""Assert single-source ownership, source-checkout imports and exact staging."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
from stage_preview import MODULES, PROJECT, SOURCE, ROOT

def main():
    lab = ROOT / "research/qcontract_v0"
    assert SOURCE.name == 'qcontract' and not (SOURCE.parent / 'qcontract_v0_preview').exists()
    assert {p.name for p in SOURCE.parent.iterdir() if p.is_dir()} == {'qcontract'}
    expected = {f"{n}.py" for n in MODULES} | {"__init__.py"}
    actual = {p.name for p in SOURCE.glob("*.py")}
    if expected != actual:
        raise SystemExit(f"module inventory mismatch: {expected ^ actual}")
    duplicate = {f"{m}.py" for m in MODULES if (lab / f"{m}.py").exists()}
    if duplicate or (lab / "preview-pyproject.toml").exists():
        raise SystemExit(f"duplicate source or metadata: {duplicate}")
    sys.path.insert(0, str(ROOT))
    for name in MODULES:
        spec = importlib.util.find_spec("research.qcontract_v0." + name)
        if spec is None or Path(spec.origin).resolve() != (SOURCE / f"{name}.py").resolve():
            raise SystemExit(f"research import does not resolve to canonical source: {name}")
    with tempfile.TemporaryDirectory() as td:
        stage = Path(td) / "stage"
        subprocess.run([sys.executable, str(lab / "stage_preview.py"), str(stage)], check=True)
        for file in expected | {"py.typed"}:
            if (SOURCE / file).read_bytes() != (stage / "src/qcontract" / file).read_bytes():
                raise SystemExit(f"staged source mismatch: {file}")
        for file in ("pyproject.toml", "LICENSE", "README.md"):
            if (PROJECT / file).read_bytes() != (stage / file).read_bytes():
                raise SystemExit(f"staged metadata mismatch: {file}")
    print(f"{len(MODULES)} modules, one source owner, identical staged source and metadata")

if __name__ == "__main__":
    main()

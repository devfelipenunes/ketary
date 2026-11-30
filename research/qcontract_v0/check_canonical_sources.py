"""Fail closed while the lab and canonical core coexist during migration."""
from pathlib import Path
from stage_preview import MODULES

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "research/qcontract_v0"
CORE = ROOT / "packages/qcontract-core/src/qcontract_v0_preview"

def main():
    expected = {f"{name}.py" for name in MODULES} | {"__init__.py"}
    actual = {p.name for p in CORE.glob("*.py")}
    if expected != actual:
        raise SystemExit(f"source inventory mismatch: {expected ^ actual}")
    for name in MODULES:
        file = f"{name}.py"
        if (CORE / file).read_bytes() != (LAB / file).read_bytes():
            raise SystemExit(f"source drift: {file}")
    print(f"{len(MODULES)} identical core modules; migration gate passed")

if __name__ == "__main__":
    main()

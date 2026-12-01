"""Fail-closed repository surface check; no retired SDK installation."""
import json
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
def main():
    forbidden=("src","tests","tests_dynamic","tests_external","examples","pyproject.toml",
               "scripts/rehearse_namespace_migration.py","scripts/qualify_namespace_compatibility.py",
               "docs/legacy-sdk.md")
    assert all(not (ROOT/p).exists() for p in forbidden)
    m=json.loads((ROOT/"docs/repository-retirement.json").read_text())
    actual={p.relative_to(ROOT).as_posix() for p in (ROOT/".github/workflows").glob("*.yml")}
    assert actual==set(m["retained_workflows"])|{".github/workflows/qcontract-repository-surface.yml"}
    for p in ("packages/qcontract-core/pyproject.toml","packages/qcontract-native-api/pyproject.toml",
              "packages/qcontract-native-engine/pyo3/Cargo.toml"):
        assert (ROOT/p).is_file()
    for p in m["removed"]:
        assert not (ROOT/p["path"]).exists(),p["path"]
    print(json.dumps({"status":"passed","retired_paths":len(m["removed"]),"current_workflows":len(actual),
                      "scope":"repository surface only; package correctness separately tested"}))
if __name__=="__main__":main()

"""Inventory retired workflow commands against exact archived blobs.

This is a textual lead generator, not a semantic coverage or protection audit.
Run with a separate checkout of the manifest's base commit.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args]).decode().strip()


def commands(raw):
    rows = []
    for line in raw.splitlines():
        line = line.strip()
        line = re.sub(r"^(?:- )?run:\s*", "", line)
        if re.match(r"^(python(?:3)? |pytest |cargo (?:test|run|bench)|maturin build|bash |\./)", line):
            if not re.match(r"^(python(?:3)? -m pip |python -m venv )", line):
                rows.append(line)
    return sorted(set(rows))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    m = json.loads((ROOT / "docs/repository-retirement.json").read_text())
    assert git(args.archive, "rev-parse", "HEAD") == m["base"]
    retired = {x["path"]:x["git_blob_sha"] for x in m["removed"]
               if x["path"].startswith(".github/workflows/")}
    current = set(m["retained_workflows"]) | {".github/workflows/qcontract-repository-surface.yml"}
    actual = {p.relative_to(ROOT).as_posix() for p in (ROOT / ".github/workflows").glob("*.yml")}
    assert len(retired) == 93 and len(m["retained_workflows"]) == len(set(m["retained_workflows"]))
    assert current == actual and not current & set(retired), (current - actual, actual - current)
    current_commands = {p:commands((ROOT/p).read_text(encoding="utf-8")) for p in sorted(current)}
    rows = []
    for path, sha in sorted(retired.items()):
        assert git(args.archive, "rev-parse", "HEAD:"+path) == sha, path
        raw = (args.archive/path).read_text(encoding="utf-8")
        entries = [{"command":cmd,"exact_current_workflows":[p for p,cmds in current_commands.items() if cmd in cmds]}
                   for cmd in commands(raw)]
        rows.append({"path":path,"blob":sha,"commands":entries,
                     "review":"candidate-overlap" if any(x["exact_current_workflows"] for x in entries)
                     else "manual-review-no-exact-command"})
    counts = {"retired":len(rows),"current":len(current),
              "candidate_overlap":sum(r["review"]=="candidate-overlap" for r in rows),
              "manual_review":sum(r["review"]!="candidate-overlap" for r in rows)}
    print(json.dumps({"schema":"qcontract.workflow-retirement-review/v1",
                      "archive":m["base"],"commit":git(ROOT,"rev-parse","HEAD"),
                      "counts":counts,"rows":rows,
                      "semantic_equivalence_established":False,
                      "required_checks_verified":False},indent=2))


if __name__ == "__main__":
    main()

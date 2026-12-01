"""Inventory and rehearse the historical namespace migration in a detached worktree.
No commits, remote writes, publication or production compatibility claim.
Repository links and legal notices are intentionally preserved.
"""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

OLD = "ke" + "tary"
PATTERN = re.compile(re.escape(OLD), re.IGNORECASE)
REPOSITORY = "devfelipenunes/" + OLD
NEW = "qcontract_legacy"

def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])

def replacement(match):
    word = match.group()
    if word.isupper():
        return NEW.upper()
    if word[:1].isupper():
        return "QContractLegacy"
    return NEW

def transform(text):
    # The current repository has not been renamed. Do not break source links.
    parts = text.split(REPOSITORY)
    return REPOSITORY.join(PATTERN.sub(replacement, x) for x in parts)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--worktree", type=Path, required=True)
    p.add_argument("--report", type=Path, required=True)
    a = p.parse_args()
    root = a.worktree.resolve()
    original = Path(__file__).resolve().parents[1]
    if root == original or not (root / ".git").is_file():
        raise SystemExit("require separate detached git worktree")
    if git(root, "status", "--porcelain"):
        raise SystemExit("worktree must be clean")
    if subprocess.run(["git", "-C", str(root), "symbolic-ref", "-q", "HEAD"], capture_output=True).returncode == 0:
        raise SystemExit("worktree must be detached")
    files = [os.fsdecode(x) for x in git(root, "ls-files", "-z").split(b"\0") if x]
    rows = []
    preserved = []
    renames = []
    kinds = collections.Counter()
    for name in files:
        path = root / name
        if path.is_symlink() or not path.is_file():
            raise SystemExit(f"unexpected tracked path: {name}")
        before = path.read_bytes()
        matches = list(PATTERN.finditer(name))
        try:
            text = before.decode("utf-8")
        except UnicodeError:
            if matches or OLD.encode() in before.lower():
                preserved.append({"path": name, "reason": "binary/non-UTF8"})
            continue
        hits = list(PATTERN.finditer(text))
        if not hits and not matches:
            continue
        # Do not modify legal notices even for this rehearsal.
        if path.name.upper() in {"LICENSE", "NOTICE", "COPYING"}:
            preserved.append({"path": name, "reason": "legal notice", "occurrences": len(hits)})
            continue
        new_name = PATTERN.sub(replacement, name)
        new_text = transform(text)
        after = new_text.encode("utf-8")
        if new_name != name:
            dest = root / new_name
            if dest.exists():
                raise SystemExit(f"rename collision: {new_name}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            path.rename(dest)
            path = dest
            renames.append({"from": name, "to": new_name})
        if after != before:
            path.write_bytes(after)
        residual = len(PATTERN.findall(new_text))
        kinds[name.split("/")[0]] += 1
        # Flag machine-readable data and schema/report lines for manual compatibility review.
        flagged = []
        for i, line in enumerate(text.splitlines(), 1):
            if PATTERN.search(line) and re.search(r"schema|version|digest|hash|serializ|pickle|report|identity", line, re.I):
                flagged.append(i)
        rows.append(dict(path=name, proposed_path=new_name, occurrences=len(hits),
                         residual=residual, before_sha256=sha(before), after_sha256=sha(after),
                         identity_review_lines=flagged, machine_readable=path.suffix in {".json", ".csv", ".lock", ".ipynb"}))
    # Stage only the temporary worktree; no commit or network action.
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    patch = git(root, "diff", "--cached", "--binary", "HEAD")
    a.report.mkdir(parents=True, exist_ok=True)
    (a.report / "namespace-rehearsal.patch").write_bytes(patch)
    report = dict(status="rehearsal_only", base=git(root, "rev-parse", "HEAD").decode().strip(),
                  tracked_files=len(files), affected_paths=len(rows), renamed_paths=len(renames),
                  occurrences=sum(x["occurrences"] for x in rows),
                  residual_occurrences=sum(x["residual"] for x in rows),
                  grouped_paths=dict(kinds), renames=renames, preserved=preserved,
                  identity_review_files=sum(bool(x["identity_review_lines"]) for x in rows),
                  machine_readable_files=sum(x["machine_readable"] for x in rows),
                  patch_sha256=sha(patch), rows=rows,
                  scope="Experimental mechanical rename only. Historical artifacts and schema identities require separate review; matching transformed tests does not establish compatibility with old serialized reports.")
    (a.report / "inventory.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k not in ("rows","renames")}, indent=2))

if __name__ == "__main__":
    main()

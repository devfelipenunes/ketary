"""Read-only remote branch cleanup planner. Requires git and authenticated gh.

Only exact ancestors of the current default branch are candidates. No remote
writes. Fetch updates local tracking refs; unmerged or squashed branches remain.
"""
import json
import subprocess

REPO = "devfelipenunes/ketary"
ARCHIVE = {
    "v0/public-core-identity-rehearsal",
    "research/matched-workflow-pilot",
    "research/prepared-clifford-profile",
    "research/linear-composition",
    "qualification/next-session-independent-oracle",
    "next/verification-session",
    "research/next-scientific-validation",
    "next/evidence-performance-candidate",
}

def call(*args):
    return subprocess.check_output(args, text=True).strip()

def api(path, *, paginate=False):
    args = ["gh", "api", path]
    if paginate:
        args += ["--paginate", "--slurp"]
    obj = json.loads(call(*args))
    return [item for page in obj for item in page] if paginate else obj

def main():
    remote = call("git", "remote", "get-url", "origin")
    if remote.rstrip("/").removesuffix(".git") not in {
        "https://github.com/" + REPO, "git@github.com:" + REPO,
        "ssh://git@github.com/" + REPO,
    }:
        raise SystemExit("origin must be the expected repository")
    default = api(f"repos/{REPO}")["default_branch"]
    subprocess.run(["git", "fetch", "origin", "--prune"], check=True)
    base = call("git", "rev-parse", f"refs/remotes/origin/{default}")
    branches = api(f"repos/{REPO}/branches?per_page=100", paginate=True)
    remote_base = next(b["commit"]["sha"] for b in branches if b["name"] == default)
    if base != remote_base:
        raise SystemExit("default branch changed during inventory; retry")
    prs = api(f"repos/{REPO}/pulls?state=open&per_page=100", paginate=True)
    keep = ARCHIVE | {default}
    for pr in prs:
        keep.add(pr["base"]["ref"])
        if (pr["head"].get("repo") or {}).get("full_name") == REPO:
            keep.add(pr["head"]["ref"])
    results = []
    for branch in branches:
        name, sha = branch["name"], branch["commit"]["sha"]
        if name in keep or branch["protected"]:
            status = "retain"
        else:
            proc = subprocess.run(
                ["git", "merge-base", "--is-ancestor", sha, base],
                capture_output=True,
            )
            status = {0: "eligible_exact_ancestor", 1: "retain_not_ancestor"}.get(
                proc.returncode, "retain_unverified"
            )
        results.append({"branch": name, "sha": sha, "status": status})
    print(json.dumps({"default": default, "base": base, "branches": results},
                     indent=2, sort_keys=True))

if __name__ == "__main__":
    main()

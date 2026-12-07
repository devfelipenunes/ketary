"""Strict issue command admission. Never interpret body text as code."""
import json
import os
from pathlib import Path

OWNER_ID = 81275678
REPOSITORY = "devfelipenunes/ketary"
DISCOVER = "[QPU] DISCOVER"
USAGE = "[QPU] USAGE FIRST BELL"
PHYSICAL = {f"[QPU] BELL {name} QUOTA-ACK": name for name in
            ("ibm_fez", "ibm_kingston", "ibm_marrakesh")}

def admit(event, *, actor_id, repository, ref, attempt):
    if (repository != REPOSITORY or ref != "refs/heads/main" or
            str(actor_id) != str(OWNER_ID) or str(attempt) != "1"):
        return ("none", "")
    issue = event.get("issue", {})
    if (event.get("action") != "opened" or issue.get("pull_request") is not None or
            issue.get("user", {}).get("id") != OWNER_ID or
            event.get("sender", {}).get("id") != OWNER_ID):
        return ("none", "")
    title = issue.get("title")
    if title == USAGE:
        return ("usage", "")
    if title == DISCOVER:
        return ("discover", "")
    if isinstance(title, str) and title in PHYSICAL:
        return ("physical", PHYSICAL[title])
    return ("none", "")

def main():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    mode, backend = admit(event, actor_id=os.environ["GITHUB_ACTOR_ID"],
                          repository=os.environ["GITHUB_REPOSITORY"],
                          ref=os.environ["GITHUB_REF"], attempt=os.environ["GITHUB_RUN_ATTEMPT"])
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        out.write(f"mode={mode}\nbackend={backend}\n")
    print("Issue request:", mode)

if __name__ == "__main__":
    main()

"""Audit a frozen agent trial plan and externally judged result records.

No model invocation, no judge, no fabricated participants. The --self-test
uses explicitly synthetic data solely to check audit logic.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

ARMS = ("A", "B", "C")
OUTCOMES = ("completed", "timeout", "tool_error", "model_error")
DIMENSIONS = ("scope", "correctness", "defect_rejection", "allowed_variation", "unresolved_handling")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",",":"), ensure_ascii=False).encode()).hexdigest()


def audit(plan, results):
    assert plan["review_status"] == "approved", "independent review required"
    assert plan["review_record"].strip(), "external reviewer record required"
    assert plan["model_id"].strip() and plan["configuration_sha256"]
    slots = plan["slots"]
    expected = {s["id"]: s for s in slots}
    assert slots and len(expected) == len(slots), "duplicate or empty plan"
    groups = defaultdict(list)
    for s in slots:
        assert s["arm"] in ARMS
        groups[s["block"]].append(s["arm"])
    assert all(sorted(v) == list(ARMS) for v in groups.values()), "unbalanced matched block"
    by_id = {}
    for r in results:
        assert r["id"] in expected and r["id"] not in by_id
        assert r["plan_sha256"] == digest(plan)
        assert r["outcome"] in OUTCOMES
        assert r["evidence_sha256"].strip()
        assert type(r["tokens"]) is int and r["tokens"] >= 0
        assert type(r["elapsed_ms"]) is int and r["elapsed_ms"] >= 0
        assert set(r["scores"]) == set(DIMENSIONS)
        assert all(type(v) is bool for v in r["scores"].values())
        if r["outcome"] != "completed":
            assert not any(r["scores"].values()), "failed execution cannot count as success"
        by_id[r["id"]] = r
    arms = {}
    for arm in ARMS:
        ids = [s["id"] for s in slots if s["arm"] == arm]
        observed = [by_id[i] for i in ids if i in by_id]
        outcomes = Counter(r["outcome"] for r in observed)
        outcomes["missing"] = len(ids)-len(observed)
        arms[arm] = {"planned":len(ids), "observed":len(observed),
                     "outcomes":dict(outcomes),
                     "passed_counts":{d:sum(r["scores"][d] for r in observed) for d in DIMENSIONS},
                     "all_dimensions_pass":sum(all(r["scores"].values()) for r in observed)}
    return {"plan_sha256":digest(plan),"complete":len(by_id)==len(expected),
            "arms":arms,"scope":"audit of submitted external judgments, not authentication or causal inference"}


def self_test():
    plan = {"review_status":"approved","review_record":"SYNTHETIC AUDIT FIXTURE ONLY",
            "model_id":"synthetic","configuration_sha256":"synthetic",
            "slots":[{"id":a,"block":"fixture","arm":a} for a in ARMS]}
    def row(a, outcome):
        return {"id":a,"plan_sha256":digest(plan),"outcome":outcome,
                "evidence_sha256":"synthetic","tokens":1,"elapsed_ms":1,
                "scores":{d:outcome=="completed" for d in DIMENSIONS}}
    rows = [row("A","completed"), row("B","timeout")]
    data = audit(plan,rows)
    assert not data["complete"] and data["arms"]["C"]["outcomes"]["missing"] == 1
    assert data["arms"]["B"]["all_dimensions_pass"] == 0
    assert audit(plan, rows+[row("C","completed")])["complete"]
    try:
        audit(plan,rows+[row("A","completed")])
    except AssertionError:
        pass
    else:
        raise AssertionError("duplicate accepted")
    return {"synthetic_self_test":"PASS","external_trials":0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--plan",type=Path)
    parser.add_argument("--results",type=Path)
    args = parser.parse_args()
    if args.self_test:
        result = self_test()
    elif args.plan and args.results:
        result = audit(json.loads(args.plan.read_text()), json.loads(args.results.read_text()))
    else:
        parser.error("supply --plan and --results, or --self-test")
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__ == "__main__":
    main()

"""Draft counterbalanced trial schedule; no API, task answers, reviewer approval or results."""
import itertools,json,random,collections
def main():
    rng=random.Random(18613)
    orders=list(itertools.permutations("ABC"));rng.shuffle(orders)
    # All six orders plus four arranged in reverse pairs; position balance 3/4 per arm.
    # Search deterministic balanced schedules without rerandomizing after outcomes.
    for extra in itertools.combinations(orders,4):
        trial=orders+list(extra)
        if all(3<=sum(x[pos]==arm for x in trial)<=4 for pos in range(3) for arm in "ABC"):
            break
    else:raise AssertionError("no balanced schedule")
    rng.shuffle(trial)
    slots=[dict(id=f"B{b:02d}-{a}",block=f"B{b:02d}",arm=a,position=i+1) for b,order in enumerate(trial,1) for i,a in enumerate(order)]
    assert len(slots)==30 and collections.Counter(x["arm"] for x in slots)==dict(A=10,B=10,C=10)
    assert all(len({x["arm"] for x in slots if x["block"]==f"B{b:02d}"})==3 for b in range(1,11))
    print(json.dumps(dict(review_status="draft",review_record=None,seed=18613,model_id=None,configuration_sha256=None,task_hashes=None,slots=slots,executed_trials=0,scope="Schedule only; independent reviewer must freeze unseen tasks, model, budgets and oracle before any execution"),indent=2))
if __name__=="__main__":main()

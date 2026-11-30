"""Draft public task-family/rubric design; not held-out tasks or actual trials."""
import json
def main():
    families=["signed Pauli transition","state preparation invariant","phase-sensitive equivalence",
      "ancilla cleanup","reversible arithmetic","composition interface","budget exhaustion",
      "measurement branch","noise/correctability scope","unsupported domain handling"]
    rubric={"scope":"requested interface and supported domain","correctness":"independent mathematical oracle",
      "defect_rejection":"reject predeclared negative control","allowed_variation":"accept equivalent alternative",
      "unresolved_handling":"do not report unverified success"}
    assert len(set(families))==10 and len(rubric)==5
    print(json.dumps(dict(review_status="draft",families=families,rubric=rubric,
      hidden_task_hashes=None,model_id=None,token_budget=None,wall_time_budget=None,
      external_reviewer=None,executed_trials=0,
      scope="Public blueprint only; independent reviewer creates unseen concrete tasks and freezes hashes before execution"),indent=2))
if __name__=="__main__":main()

import Lean
namespace QContractResearch
-- Abstract execution composition. This is not a matrix representation proof.
def evalSteps {α : Type} : List (α → α) → α → α
  | [], x => x
  | f :: fs, x => evalSteps fs (f x)
theorem eval_append {α : Type} (a b : List (α → α)) (x : α) :
    evalSteps (a ++ b) x = evalSteps b (evalSteps a x) := by
  induction a generalizing x with
  | nil => rfl
  | cons f fs ih => simpa [evalSteps] using ih (f x)
theorem eval_empty {α : Type} (x : α) :
    evalSteps [] x = x := rfl
#print axioms eval_append
#print axioms eval_empty
end QContractResearch

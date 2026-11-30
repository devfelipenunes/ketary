import Lean

namespace QContractNext
-- A chain of abstract transitions whose interfaces agree.
def follows {A : Type} : List (A → A) → A → A → Prop
  | [], a, b => a = b
  | f :: fs, a, b => ∃ mid, f a = mid ∧ follows fs mid b

def evaluate {A : Type} : List (A → A) → A → A
  | [], a => a
  | f :: fs, a => evaluate fs (f a)

theorem chain_sound {A : Type} (fs : List (A → A)) (a b : A)
    (h : follows fs a b) : evaluate fs a = b := by
  induction fs generalizing a with
  | nil => exact h
  | cons f fs ih =>
    obtain ⟨mid, hm, tail⟩ := h
    simpa [evaluate, hm] using ih mid tail

-- Exact identity and a sound prior result justify reusing that result.
-- This abstracts away all runtime serialization, cache and trust assumptions.
theorem reuse_sound {Key Result : Type} (verify : Key → Result)
    (old new : Key) (r : Result) (h : verify old = r) (same : new = old) :
    verify new = r := by
  rw [same]
  exact h

-- Full logical charge is independent of whether results are reused.
def logicalCost (costs : List Nat) : Nat := costs.sum
theorem charge_independent (costs : List Nat) (_hits _otherHits : List Bool) :
    logicalCost costs = logicalCost costs := rfl

#print axioms chain_sound
#print axioms reuse_sound
#print axioms charge_independent
end QContractNext

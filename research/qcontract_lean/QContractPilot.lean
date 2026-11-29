import Lean

namespace QContractResearch

-- Abstract composition, with associativity and adjoint law explicit.
-- Concrete matrix and gate semantics are not yet formalized.
theorem transition_compose {M : Type} (mul : M → M → M) (adj : M → M)
    (assoc : ∀ x y z, mul (mul x y) z = mul x (mul y z))
    (adj_mul : ∀ x y, adj (mul x y) = mul (adj y) (adj x))
    (U V A B C : M)
    (hu : mul (adj U) (mul B U) = A)
    (hv : mul (adj V) (mul C V) = B) :
    mul (adj (mul V U)) (mul C (mul V U)) = A := by
  calc
    mul (adj (mul V U)) (mul C (mul V U))
      = mul (mul (adj U) (adj V)) (mul C (mul V U)) := by rw [adj_mul]
    _ = mul (adj U) (mul (adj V) (mul C (mul V U))) := assoc _ _ _
    _ = mul (adj U) (mul (adj V) (mul (mul C V) U)) := by rw [assoc C V U]
    _ = mul (adj U) (mul (mul (adj V) (mul C V)) U) := by rw [assoc (adj V) (mul C V) U]
    _ = mul (adj U) (mul B U) := by rw [hv]
    _ = A := hu

-- Abstract trace checker; a later pilot must instantiate each step with
-- independently justified signed Pauli conjugation and concrete decoding.
def evaluate {α : Type} : List (α → α) → α → α
  | [], x => x
  | f :: fs, x => evaluate fs (f x)

def checkTrace {α : Type} [DecidableEq α] : List (α → α) → α → List α → α → Bool
  | [], x, [], goal => decide (x = goal)
  | f :: fs, x, y :: ys, goal => decide (f x = y) && checkTrace fs y ys goal
  | _, _, _, _ => false

theorem trace_sound {α : Type} [DecidableEq α]
    (steps : List (α → α)) (start : α) (trace : List α) (goal : α)
    (h : checkTrace steps start trace goal = true) :
    evaluate steps start = goal := by
  induction steps generalizing start trace with
  | nil =>
    cases trace with
    | nil => simpa [checkTrace, evaluate] using h
    | cons y ys => simp [checkTrace] at h
  | cons f fs ih =>
    cases trace with
    | nil => simp [checkTrace] at h
    | cons y ys =>
      have hh : f start = y ∧ checkTrace fs y ys goal = true := by
        simpa [checkTrace, Bool.and_eq_true] using h
      simpa [evaluate, hh.1] using ih y ys hh.2

example : checkTrace [Nat.succ, Nat.succ] 0 [1, 2] 2 = true := by decide
example : checkTrace [Nat.succ, Nat.succ] 0 [1, 3] 2 = false := by decide
example : checkTrace [Nat.succ, Nat.succ] 0 [1] 2 = false := by decide
example : checkTrace [Nat.succ] 0 [1] 3 = false := by decide

#print axioms transition_compose
#print axioms trace_sound

end QContractResearch

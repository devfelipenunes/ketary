import Lean
namespace QContractQualification
-- Abstract model: exact identity, deterministic verifier, trusted cache.
def execute {A : Type} : List (A → A) → A → A
  | [], a => a
  | f :: fs, a => execute fs (f a)
theorem execute_append {A : Type} (fs gs : List (A → A)) (a : A) :
    execute (fs ++ gs) a = execute gs (execute fs a) := by
  induction fs generalizing a with
  | nil => rfl
  | cons f fs ih => simpa [execute] using ih (f a)
def cachedResult {K R : Type} (verify : K → R) (key : K)
    (cache : Option R) : R :=
  match cache with
  | none => verify key
  | some r => r
theorem cached_sound {K R : Type} (verify : K → R) (key : K)
    (cache : Option R) (h : ∀ r, cache = some r → r = verify key) :
    cachedResult verify key cache = verify key := by
  cases cache with
  | none => rfl
  | some r => exact h r rfl
-- Each entry is (logical work, cache hit). Logical charge always includes every leaf.
def charge : List (Nat × Bool) → Nat
  | [] => 0
  | e :: es => e.1 + charge es
def replayWork : List (Nat × Bool) → Nat
  | [] => 0
  | e :: es => (if e.2 then 0 else e.1) + replayWork es
theorem replay_le_charge (es : List (Nat × Bool)) :
    replayWork es ≤ charge es := by
  induction es with
  | nil => simp [replayWork, charge]
  | cons e es ih =>
    cases e with
    | mk n hit =>
      cases hit <;> simp [replayWork, charge] <;> omega
theorem charge_equals_sum (es : List (Nat × Bool)) :
    charge es = (es.map Prod.fst).sum := by
  induction es with
  | nil => rfl
  | cons e es ih => simp [charge, ih]
theorem equal_cost_equal_charge (xs ys : List (Nat × Bool))
    (h : xs.map Prod.fst = ys.map Prod.fst) : charge xs = charge ys := by
  rw [charge_equals_sum, charge_equals_sum, h]
def admitted (es : List (Nat × Bool)) (budget : Nat) : Prop :=
  0 < budget ∧ budget ≤ 2000000 ∧ 0 < es.length ∧ es.length ≤ 256 ∧ charge es ≤ budget
theorem admitted_replay_bounded (es : List (Nat × Bool)) (budget : Nat)
    (h : admitted es budget) : replayWork es ≤ budget := by
  exact Nat.le_trans (replay_le_charge es) h.2.2.2.2
theorem overbudget_rejected (es : List (Nat × Bool)) (budget : Nat)
    (h : budget < charge es) : ¬ admitted es budget := by
  intro ha
  exact (Nat.not_le_of_lt h) ha.2.2.2.2
#print axioms execute_append
#print axioms cached_sound
#print axioms replay_le_charge
#print axioms charge_equals_sum
#print axioms equal_cost_equal_charge
#print axioms admitted_replay_bounded
#print axioms overbudget_rejected
instance (es : List (Nat × Bool)) (budget : Nat) : Decidable (admitted es budget) := by
  unfold admitted
  infer_instance
-- Export finite boundary fixtures from the executable model; not a refinement proof.
def vectors : Nat → List (List Nat)
  | 0 => [[]]
  | n+1 => (List.range 4).flatMap (fun x => (vectors n).map (fun xs => x :: xs))
def fixtureRow (costs : List Nat) (budget : Nat) : String :=
  let cold : List (Nat × Bool) := List.map (fun c => (c,false)) costs
  let hot : List (Nat × Bool) := List.map (fun c => (c,true)) costs
  let allowed := decide (admitted cold budget)
  s!"BRIDGE|{String.intercalate "," (List.map toString costs)}|{budget}|{allowed}|{charge cold}|{replayWork cold}|{replayWork hot}"
def fixtureRows : List String :=
  List.flatMap (fun n : Nat =>
    List.flatMap (fun costs : List Nat =>
      List.map (fixtureRow costs) [1,2,3,4,5,7,9]) (vectors n)) [1,2,3]
#eval IO.println (String.intercalate "\n" fixtureRows)
end QContractQualification

import Std
namespace QContractEvidenceAccounting
-- A length model of compact canonical array encoding, not a JSON lexer proof.
def rowCosts : List Nat → Nat
  | [] => 0
  | a :: as => a + (if as.isEmpty then 0 else 1) + rowCosts as
def arrayCost (rows : List Nat) : Nat := 2 + rowCosts rows
theorem append_row_cost (rs : List Nat) (r : Nat) :
    rowCosts (rs ++ [r]) = rowCosts rs + (if rs.isEmpty then 0 else 1) + r := by
  induction rs with
  | nil => simp [rowCosts]
  | cons a as ih =>
    cases as with
    | nil => simp [rowCosts]
    | cons b bs =>
      change rowCosts ((b :: bs) ++ [r]) = rowCosts (b :: bs) + 1 + r at ih
      change a + 1 + rowCosts ((b :: bs) ++ [r]) = a + 1 + rowCosts (b :: bs) + 1 + r
      omega
theorem incremental_cost (rs : List Nat) (r base : Nat) :
    base + rowCosts (rs ++ [r]) = base + rowCosts rs + (if rs.isEmpty then 0 else 1) + r := by
  rw [append_row_cost]
  omega
theorem cap_decision (rs : List Nat) (r base cap : Nat) :
    base + rowCosts (rs ++ [r]) ≤ cap ↔
    base + rowCosts rs + (if rs.isEmpty then 0 else 1) + r ≤ cap := by
  rw [incremental_cost]
-- Model a canonical nested encoding as a contiguous byte sequence.
theorem subtree_bound (pre inner post : List UInt8) :
    inner.length ≤ (pre ++ inner ++ post).length := by
  simp only [List.length_append]
  omega
theorem nested_cap (pre inner post : List UInt8) (cap : Nat)
    (h : (pre ++ inner ++ post).length ≤ cap) : inner.length ≤ cap :=
  Nat.le_trans (subtree_bound pre inner post) h
-- Conditional replay transport. The codec roundtrip is a hypothesis,
-- not a theorem about Python JSON or its duplicate-key parser.
theorem structured_transport {A B R : Type} (encode : A → B) (decode : B → Option A)
    (check : A → R) (a : A) (h : decode (encode a) = some a) :
    (decode (encode a)).map check = some (check a) := by
  rw [h]
  rfl
#print axioms append_row_cost
#print axioms incremental_cost
#print axioms cap_decision
#print axioms subtree_bound
#print axioms nested_cap
#print axioms structured_transport
end QContractEvidenceAccounting

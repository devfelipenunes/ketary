import Integrated
namespace QContractBounds
open QContractRefinement QContractIntegrated QContractWideModel
def bounded (n : Nat) (a : Mask) : Prop := a.x < 2^n ∧ a.z < 2^n
theorem toggle_bounded (m i n : Nat) (b : Bool) (hm : m < 2^n) (hi : i < n) :
    toggle m i b < 2^n := by
  cases b with
  | false => simpa [toggle] using hm
  | true =>
    exact Nat.xor_lt_two_pow hm (Nat.pow_lt_pow_right (by decide) hi)
theorem step_bounded {n : Nat} (op : Op n) (a : Mask) (h : bounded n a) :
    bounded n (maskStep op a) := by
  cases op with
  | h i =>
    exact ⟨toggle_bounded _ _ _ _ h.1 i.isLt,toggle_bounded _ _ _ _ h.2 i.isLt⟩
  | s i =>
    exact ⟨h.1,toggle_bounded _ _ _ _ h.2 i.isLt⟩
  | sdg i =>
    exact ⟨h.1,toggle_bounded _ _ _ _ h.2 i.isLt⟩
  | x i => exact h
  | z i => exact h
  | cx c t distinct =>
    exact ⟨toggle_bounded _ _ _ _ h.1 t.isLt,toggle_bounded _ _ _ _ h.2 c.isLt⟩
theorem run_bounded {n : Nat} (gs : List (Op n)) (a : Mask) (h : bounded n a) :
    bounded n (maskRun gs a) := by
  induction gs generalizing a with
  | nil => exact h
  | cons g gs ih => exact ih (maskStep g a) (step_bounded g a h)
theorem bounded_raw_valid (n : Nat) (a : Mask) (lo : 1 ≤ n) (hi : n ≤ 1024)
    (h : bounded n a) : maskValid (toRaw n a) := by
  refine ⟨lo,hi,h.1,h.2,?_⟩
  cases hn : a.neg <;> simp [toRaw, hn]
theorem trace_bounded {n : Nat} (gs : List (Op n)) (a : Mask)
    (lo : 1 ≤ n) (hi : n ≤ 1024) (h : bounded n a) :
    ∀ row ∈ maskTrace gs a, row.width = n ∧ maskValid row := by
  induction gs generalizing a with
  | nil => simp [maskTrace]
  | cons g gs ih =>
    intro row hr
    simp only [maskTrace,List.mem_cons] at hr
    rcases hr with eq | tail
    · subst row
      exact ⟨rfl,bounded_raw_valid n (maskStep g a) lo hi (step_bounded g a h)⟩
    · exact ih (maskStep g a) (step_bounded g a h) row tail
#print axioms toggle_bounded
#print axioms step_bounded
#print axioms run_bounded
#print axioms bounded_raw_valid
#print axioms trace_bounded
end QContractBounds

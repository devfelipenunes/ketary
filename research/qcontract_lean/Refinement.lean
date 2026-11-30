import Connected
import Init.Data.Nat.Bitwise.Lemmas
namespace QContractRefinement
open QContractWideModel QContractConnected QContractExactLocal

structure Mask where
  x : Nat
  z : Nat
  neg : Bool
def toggle (m i : Nat) (b : Bool) : Nat :=
  if b then m ^^^ 2^i else m
theorem toggle_read (m i j : Nat) (b : Bool) :
    (toggle m i b).testBit j =
      if j = i then Bool.xor (m.testBit j) b else m.testBit j := by
  by_cases h : j = i
  · subst j
    cases b <;> cases hb : m.testBit i <;> simp [toggle,Nat.testBit_two_pow,hb,Bool.xor]
  · have h' : i ≠ j := Ne.symm h
    cases b <;> cases hb : m.testBit j <;> simp [toggle,Nat.testBit_two_pow,h,h',hb,Bool.xor]
theorem and_read (m k i : Nat) :
    (m &&& k).testBit i = (m.testBit i && k.testBit i) :=
  Nat.testBit_and m k i
theorem xor_read (m k i : Nat) :
    (m ^^^ k).testBit i = Bool.xor (m.testBit i) (k.testBit i) :=
  Nat.testBit_xor m k i
theorem toggle_twice (m i : Nat) (b : Bool) :
    toggle (toggle m i b) i b = m := by
  apply Nat.eq_of_testBit_eq
  intro j
  rw [toggle_read,toggle_read]
  by_cases h : j = i <;> cases b <;> cases hb : m.testBit j <;> simp [h,hb,Bool.xor]
def maskView (n : Nat) (a : Mask) : Wide n :=
  ⟨fun i => a.x.testBit i.val,fun i => a.z.testBit i.val,a.neg⟩
def maskH (a : Mask) (i : Nat) : Mask :=
  let x := a.x.testBit i
  let z := a.z.testBit i
  let change := Bool.xor x z
  ⟨toggle a.x i change,toggle a.z i change,Bool.xor a.neg (x && z)⟩
def maskCX (a : Mask) (c t : Nat) : Mask :=
  ⟨toggle a.x t (a.x.testBit c),toggle a.z c (a.z.testBit t),
    Bool.xor a.neg (a.x.testBit c && a.z.testBit t &&
      !(Bool.xor (a.x.testBit t) (a.z.testBit c)))⟩
theorem fin_val_eq {n : Nat} (i j : Fin n) : (j.val = i.val) ↔ j = i :=
  ⟨fun h => Fin.ext h,fun h => congrArg Fin.val h⟩
theorem mask_h_read {n : Nat} (a : Mask) (i j : Fin n) :
    (maskView n (maskH a i.val)).x j = (hGate (maskView n a) i).x j ∧
    (maskView n (maskH a i.val)).z j = (hGate (maskView n a) i).z j ∧
    (maskView n (maskH a i.val)).neg = (hGate (maskView n a) i).neg := by
  by_cases h : j = i
  · subst j
    cases hx : a.x.testBit i.val <;> cases hz : a.z.testBit i.val <;>
      simp [maskView,maskH,hGate,writeBit,toggle_read,hx,hz,Bool.xor]
  · have hv : j.val ≠ i.val := fun e => h (Fin.ext e)
    simp [maskView,maskH,hGate,writeBit,toggle_read,h,hv]
theorem mask_cx_read {n : Nat} (a : Mask) (c t j : Fin n) :
    (maskView n (maskCX a c.val t.val)).x j = (cxGate (maskView n a) c t).x j ∧
    (maskView n (maskCX a c.val t.val)).z j = (cxGate (maskView n a) c t).z j ∧
    (maskView n (maskCX a c.val t.val)).neg = (cxGate (maskView n a) c t).neg := by
  by_cases ht : j = t
  · subst j
    by_cases hc : t = c
    · subst t
      simp [maskView,maskCX,cxGate,writeBit,toggle_read]
    · simp [maskView,maskCX,cxGate,writeBit,toggle_read,fin_val_eq,hc]
  · by_cases hc : j = c
    · subst j
      simp [maskView,maskCX,cxGate,writeBit,toggle_read,fin_val_eq,ht]
    · simp [maskView,maskCX,cxGate,writeBit,toggle_read,fin_val_eq,ht,hc]

-- Basis permutation on arbitrary finite width. Spectator entries factor independently.
def basisCX {n : Nat} (c t : Fin n) (v : Fin n → Bool) : Fin n → Bool :=
  writeBit v t (Bool.xor (v t) (v c))
theorem basis_cx_involution {n : Nat} (c t : Fin n) (h : c ≠ t)
    (v : Fin n → Bool) : basisCX c t (basisCX c t v) = v := by
  funext j
  by_cases ht : j = t
  · subst j
    cases hc : v c <;> cases hv : v t <;> simp [basisCX,writeBit,h,hc,hv,Bool.xor]
  · simp [basisCX,writeBit,ht]
def background {n : Nat} (factor : Fin n → Bool → Bool → G)
    (ws : List (Fin n)) (r s : Fin n → Bool) : G :=
  match ws with
  | [] => one
  | i :: is => gm (factor i (r i) (s i)) (background factor is r s)
theorem background_cx_unchanged {n : Nat} (factor : Fin n → Bool → Bool → G)
    (ws : List (Fin n)) (c t : Fin n) (r s : Fin n → Bool)
    (h : ∀ i ∈ ws, i ≠ t) :
    background factor ws (basisCX c t r) (basisCX c t s) = background factor ws r s := by
  induction ws with
  | nil => rfl
  | cons i is ih =>
    have hi : i ≠ t := h i (by simp)
    have hs : ∀ j ∈ is, j ≠ t := fun j hj => h j (by simp [hj])
    simp only [background]
    rw [ih hs]
    simp [basisCX,writeBit,hi]
def blockEntry {n : Nat} (a : Wide n) (c t : Fin n)
    (factor : Fin n → Bool → Bool → G) (ws : List (Fin n))
    (r s : Fin n → Bool) : G :=
  gm (tensorEntry (project a c t) (r c) (r t) (s c) (s t)) (background factor ws r s)
theorem tensor_cx_context {n : Nat} (a : Wide n) (c t : Fin n) (h : c ≠ t)
    (factor : Fin n → Bool → Bool → G) (ws : List (Fin n))
    (r s : Fin n → Bool) (hs : ∀ i ∈ ws, i ≠ t) :
    blockEntry a c t factor ws (basisCX c t r) (basisCX c t s) =
      blockEntry (cxGate a c t) c t factor ws r s := by
  unfold blockEntry
  rw [background_cx_unchanged factor ws c t r s hs,project_cx a c t h]
  simp only [basisCX,writeBit,if_pos rfl,if_neg h]
  exact congrArg (fun k => gm k (background factor ws r s))
    (exact_cx_entry (project a c t) (r c) (r t) (s c) (s t))
#print axioms toggle_read
#print axioms and_read
#print axioms xor_read
#print axioms toggle_twice
#print axioms mask_h_read
#print axioms mask_cx_read
#print axioms basis_cx_involution
#print axioms background_cx_unchanged
#print axioms tensor_cx_context
end QContractRefinement

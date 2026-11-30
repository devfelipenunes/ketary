import Refinement
namespace QContractIntegrated
open QContractWideModel QContractRefinement

def wideS {n : Nat} (a : Wide n) (i : Fin n) (inverse : Bool) : Wide n :=
  ⟨a.x,writeBit a.z i (Bool.xor (a.z i) (a.x i)),
   Bool.xor a.neg (a.x i && (if inverse then a.z i else !a.z i))⟩
def wideX {n : Nat} (a : Wide n) (i : Fin n) : Wide n :=
  ⟨a.x,a.z,Bool.xor a.neg (a.z i)⟩
def wideZ {n : Nat} (a : Wide n) (i : Fin n) : Wide n :=
  ⟨a.x,a.z,Bool.xor a.neg (a.x i)⟩
def maskS (a : Mask) (i : Nat) (inverse : Bool) : Mask :=
  ⟨a.x,toggle a.z i (a.x.testBit i),
    Bool.xor a.neg (a.x.testBit i && (if inverse then a.z.testBit i else !(a.z.testBit i)))⟩
def maskX (a : Mask) (i : Nat) : Mask :=
  ⟨a.x,a.z,Bool.xor a.neg (a.z.testBit i)⟩
def maskZ (a : Mask) (i : Nat) : Mask :=
  ⟨a.x,a.z,Bool.xor a.neg (a.x.testBit i)⟩
theorem wide_ext {n : Nat} (a b : Wide n)
    (hx : ∀ i, a.x i = b.x i) (hz : ∀ i, a.z i = b.z i)
    (hn : a.neg = b.neg) : a = b := by
  have xx : a.x = b.x := funext hx
  have zz : a.z = b.z := funext hz
  cases a
  cases b
  simp_all
theorem mask_s_view {n : Nat} (a : Mask) (i : Fin n) (inverse : Bool) :
    maskView n (maskS a i.val inverse) = wideS (maskView n a) i inverse := by
  apply wide_ext
  · intro j; rfl
  · intro j
    by_cases h : j = i
    · subst j
      simp [maskView,maskS,wideS,writeBit,toggle_read]
    · have hv : j.val ≠ i.val := fun e => h (Fin.ext e)
      simp [maskView,maskS,wideS,writeBit,toggle_read,h,hv]
  · rfl
theorem mask_x_view {n : Nat} (a : Mask) (i : Fin n) :
    maskView n (maskX a i.val) = wideX (maskView n a) i := by rfl
theorem mask_z_view {n : Nat} (a : Mask) (i : Fin n) :
    maskView n (maskZ a i.val) = wideZ (maskView n a) i := by rfl
theorem mask_h_view {n : Nat} (a : Mask) (i : Fin n) :
    maskView n (maskH a i.val) = hGate (maskView n a) i := by
  apply wide_ext
  · intro j; exact (mask_h_read a i j).1
  · intro j; exact (mask_h_read a i j).2.1
  · exact (mask_h_read a i i).2.2
theorem mask_cx_view {n : Nat} (a : Mask) (c t : Fin n) :
    maskView n (maskCX a c.val t.val) = cxGate (maskView n a) c t := by
  apply wide_ext
  · intro j; exact (mask_cx_read a c t j).1
  · intro j; exact (mask_cx_read a c t j).2.1
  · exact (mask_cx_read a c t c).2.2
inductive Op (n : Nat) where
  | h (i : Fin n)
  | s (i : Fin n)
  | sdg (i : Fin n)
  | x (i : Fin n)
  | z (i : Fin n)
  | cx (c t : Fin n) (distinct : c ≠ t)
def maskStep {n : Nat} (op : Op n) (a : Mask) : Mask :=
  match op with
  | .h i => maskH a i.val
  | .s i => maskS a i.val false
  | .sdg i => maskS a i.val true
  | .x i => maskX a i.val
  | .z i => maskZ a i.val
  | .cx c t _ => maskCX a c.val t.val
def wideStep {n : Nat} (op : Op n) (a : Wide n) : Wide n :=
  match op with
  | .h i => hGate a i
  | .s i => wideS a i false
  | .sdg i => wideS a i true
  | .x i => wideX a i
  | .z i => wideZ a i
  | .cx c t _ => cxGate a c t
theorem step_refines {n : Nat} (op : Op n) (a : Mask) :
    maskView n (maskStep op a) = wideStep op (maskView n a) := by
  cases op with
  | h i => exact mask_h_view a i
  | s i => exact mask_s_view a i false
  | sdg i => exact mask_s_view a i true
  | x i => exact mask_x_view a i
  | z i => exact mask_z_view a i
  | cx c t h => exact mask_cx_view a c t
def maskRun {n : Nat} : List (Op n) → Mask → Mask
  | [], a => a
  | g :: gs, a => maskRun gs (maskStep g a)
def wideRun {n : Nat} : List (Op n) → Wide n → Wide n
  | [], a => a
  | g :: gs, a => wideRun gs (wideStep g a)
theorem run_refines {n : Nat} (gs : List (Op n)) (a : Mask) :
    maskView n (maskRun gs a) = wideRun gs (maskView n a) := by
  induction gs generalizing a with
  | nil => rfl
  | cons g gs ih =>
    simp only [maskRun,wideRun]
    rw [ih,step_refines]
-- Structured fields after parsing; identity is a typed key, not SHA-256 semantics.
def toRaw (n : Nat) (a : Mask) : RawMask :=
  ⟨n,a.x,a.z,if a.neg then 1 else 0⟩
def maskTrace {n : Nat} : List (Op n) → Mask → List RawMask
  | [], _ => []
  | g :: gs, a => let b := maskStep g a; toRaw n b :: maskTrace gs b
theorem trace_length {n : Nat} (gs : List (Op n)) (a : Mask) :
    (maskTrace gs a).length = gs.length := by
  induction gs generalizing a with
  | nil => rfl
  | cons g gs ih => simp [maskTrace,ih]
structure Envelope (K : Type) where
  schema : Nat
  key : K
  trace : List RawMask
  goal : RawMask
def rowsValid (n : Nat) (rs : List RawMask) : Bool :=
  rs.all (fun r => decide (r.width = n ∧ maskValid r))
def checkEnvelope {n : Nat} {K : Type} [DecidableEq K] (expected : K)
    (gs : List (Op n)) (a : Mask) (e : Envelope K) : Bool :=
  decide (e.schema = 1 ∧ e.key = expected ∧ gs.length ≤ 4096 ∧
    maskValid (toRaw n a) ∧ maskValid e.goal ∧
    rowsValid n e.trace = true ∧ e.trace = maskTrace gs a ∧ e.goal = toRaw n (maskRun gs a))
theorem envelope_sound {n : Nat} {K : Type} [DecidableEq K] (expected : K)
    (gs : List (Op n)) (a : Mask) (e : Envelope K)
    (h : checkEnvelope expected gs a e = true) :
    e.key = expected ∧ e.trace.length = gs.length ∧
    e.goal = toRaw n (maskRun gs a) ∧ maskValid e.goal ∧
    maskView n (maskRun gs a) = wideRun gs (maskView n a) := by
  have hh : e.schema = 1 ∧ e.key = expected ∧ gs.length ≤ 4096 ∧
    maskValid (toRaw n a) ∧ maskValid e.goal ∧
    rowsValid n e.trace = true ∧ e.trace = maskTrace gs a ∧ e.goal = toRaw n (maskRun gs a) := by
    simpa [checkEnvelope] using h
  refine ⟨hh.2.1,?_,hh.2.2.2.2.2.2.2,hh.2.2.2.2.1,run_refines gs a⟩
  rw [hh.2.2.2.2.2.2.1,trace_length]
#print axioms mask_s_view
#print axioms mask_x_view
#print axioms mask_z_view
#print axioms mask_h_view
#print axioms mask_cx_view
#print axioms step_refines
#print axioms run_refines
#print axioms trace_length
#print axioms envelope_sound
end QContractIntegrated

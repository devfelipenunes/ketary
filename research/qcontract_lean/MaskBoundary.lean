import WideCertificate
namespace QContractResearch

-- Typed numeric boundary after parsing. JSON, digest authenticity,
-- Python exceptions and byte limits are deliberately outside this model.
structure RawMask where
  x : Nat
  z : Nat
  sign : Nat
  deriving DecidableEq, Repr

def admissibleMask (n : Nat) (r : RawMask) : Bool :=
  decide (0 < n ∧ n ≤ 1024 ∧ r.x < 2^n ∧ r.z < 2^n ∧ r.sign ≤ 1)

def decodeRaw (n : Nat) (r : RawMask) : Option (WidePauli n) :=
  if admissibleMask n r then some (decodeMasks n r.x r.z (r.sign == 1)) else none

theorem decodeRaw_sound (n : Nat) (r : RawMask) (a : WidePauli n)
    (h : decodeRaw n r = some a) :
    0 < n ∧ n ≤ 1024 ∧ r.x < 2^n ∧ r.z < 2^n ∧ r.sign ≤ 1 ∧
      a = decodeMasks n r.x r.z (r.sign == 1) := by
  unfold decodeRaw at h
  split at h
  · rename_i hv
    have hd : 0 < n ∧ n ≤ 1024 ∧ r.x < 2^n ∧ r.z < 2^n ∧ r.sign ≤ 1 := by
      simpa [admissibleMask] using hv
    have he : decodeMasks n r.x r.z (r.sign == 1) = a := Option.some.inj h
    exact ⟨hd.1,hd.2.1,hd.2.2.1,hd.2.2.2.1,hd.2.2.2.2,he.symm⟩
  · contradiction

theorem decodeRaw_reject_outside (n : Nat) (r : RawMask) (h : 2^n ≤ r.x) :
    decodeRaw n r = none := by
  unfold decodeRaw
  have hx : ¬ r.x < 2^n := by omega
  simp [admissibleMask,hx]

-- Bit-level refinement primitives for nonnegative packed masks.
-- Not a proof of Python's signed complement or bit-sliced whole kernel.
def toggleMask (x : Nat) (i : Nat) (enable : Bool) : Nat :=
  x ^^^ (if enable then 2^i else 0)

theorem toggleMask_at (x i : Nat) (enable : Bool) :
    (toggleMask x i enable).testBit i = Bool.xor (x.testBit i) enable := by
  cases enable <;> simp [toggleMask,Nat.testBit_two_pow]

theorem toggleMask_other (x i j : Nat) (enable : Bool) (h : i ≠ j) :
    (toggleMask x i enable).testBit j = x.testBit j := by
  cases enable <;> simp [toggleMask,Nat.testBit_two_pow,h]

theorem packed_xor_pointwise (x y i : Nat) :
    (x ^^^ y).testBit i = Bool.xor (x.testBit i) (y.testBit i) := by
  exact Nat.testBit_xor x y i

theorem packed_and_pointwise (x y i : Nat) :
    (x &&& y).testBit i = (x.testBit i && y.testBit i) := by
  exact Nat.testBit_and x y i

#print axioms decodeRaw_sound
#print axioms decodeRaw_reject_outside
#print axioms toggleMask_at
#print axioms toggleMask_other
#print axioms packed_xor_pointwise
#print axioms packed_and_pointwise
end QContractResearch

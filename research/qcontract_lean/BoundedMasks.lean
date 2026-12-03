import EndToEnd
namespace QContractResearch

def boundedPacked (n : Nat) (a : Packed) : Prop := a.x < 2^n ∧ a.z < 2^n

theorem boundedNat_bits_injective (n x y : Nat) (hx : x < 2^n) (hy : y < 2^n)
    (h : ∀ i : Fin n, x.testBit i.val = y.testBit i.val) : x = y := by
  apply Nat.eq_of_testBit_eq
  intro i
  by_cases hi : i < n
  · exact h ⟨i,hi⟩
  · have hn : n ≤ i := by omega
    have hpow : (2 : Nat)^n ≤ 2^i := Nat.pow_le_pow_right (by decide) hn
    rw [Nat.testBit_lt_two_pow (Nat.lt_of_lt_of_le hx hpow),
      Nat.testBit_lt_two_pow (Nat.lt_of_lt_of_le hy hpow)]

theorem boundedUnpack_injective {n : Nat} (a b : Packed)
    (ha : boundedPacked n a) (hb : boundedPacked n b)
    (h : (unpack a : WidePauli n) = unpack b) : a = b := by
  have hx := congrArg WidePauli.x h
  have hz := congrArg WidePauli.z h
  have hs := congrArg WidePauli.negative h
  have ex := boundedNat_bits_injective n a.x b.x ha.1 hb.1 (fun i => congrFun hx i)
  have ez := boundedNat_bits_injective n a.z b.z ha.2 hb.2 (fun i => congrFun hz i)
  change a.negative = b.negative at hs
  cases a; cases b
  simp_all [Packed.mk.injEq]

theorem boundedToggle {n : Nat} (x : Nat) (i : Fin n) (b : Bool)
    (h : x < 2^n) : toggleMask x i.val b < 2^n := by
  apply Nat.lt_pow_two_of_testBit
  intro j hj
  have hne : i.val ≠ j := by have hi := i.isLt; omega
  rw [toggleMask_other _ _ _ _ hne]
  exact Nat.testBit_lt_two_pow (Nat.lt_of_lt_of_le h (Nat.pow_le_pow_right (by decide) hj))

theorem boundedWrite {n : Nat} (x : Nat) (i : Fin n) (b : Bool)
    (h : x < 2^n) : writeMask x i.val b < 2^n := by
  exact boundedToggle x i _ h

theorem boundedPair {n : Nat} (x : Nat) (p : WirePair n) (c t : Bool)
    (h : x < 2^n) : writePairMask x p c t < 2^n := by
  exact boundedWrite _ p.t t (boundedWrite x p.c c h)

theorem boundedPackedStep {n : Nat} (op : WideOp n) (a : Packed)
    (h : boundedPacked n a) : boundedPacked n (packedStep op a) := by
  cases op with
  | one g i =>
    exact ⟨boundedWrite a.x i _ h.1,boundedWrite a.z i _ h.2⟩
  | cx p =>
    exact ⟨boundedPair a.x p _ _ h.1,boundedPair a.z p _ _ h.2⟩

theorem boundedPackedWalk {n : Nat} (ops : List (WideOp n)) (a : Packed)
    (h : boundedPacked n a) : boundedPacked n (packedWalk ops a) := by
  induction ops generalizing a with
  | nil => exact h
  | cons op ops ih => exact ih _ (boundedPackedStep op a h)

theorem admittedReplay_fail_wide {n : Nat} (ops : List (WideOp n)) (a claimed : Packed)
    (states : List Packed) (budget : Nat)
    (ha : boundedPacked n a) (hb : boundedPacked n claimed)
    (h : checkBoundedReplay ops a claimed states budget false = true) :
    wideWalk ops (unpack a) ≠ unpack claimed := by
  intro he
  have hw : (unpack (packedWalk ops a) : WidePauli n) = unpack claimed := by
    rw [packedWalk_refines]; exact he
  exact boundedReplay_fail ops a claimed states budget h
    (boundedUnpack_injective _ _ (boundedPackedWalk ops a ha) hb hw)

#print axioms boundedNat_bits_injective
#print axioms boundedUnpack_injective
#print axioms boundedToggle
#print axioms boundedWrite
#print axioms boundedPair
#print axioms boundedPackedStep
#print axioms boundedPackedWalk
#print axioms admittedReplay_fail_wide
end QContractResearch

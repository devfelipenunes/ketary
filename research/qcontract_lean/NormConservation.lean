import NormalizedAlgebra
namespace QContractResearch

-- Squared Gaussian norm. The unnormalized H doubles it.  All other
-- Clifford gates preserve it exactly, for arbitrary integer coordinates.
def normGI (a : GI) : Int := a.re*a.re + a.im*a.im
def normVec (v : Vec4) : Int :=
  normGI v.v00 + normGI v.v01 + normGI v.v10 + normGI v.v11

theorem normGI_neg (a : GI) : normGI (gneg a) = normGI a := by
  cases a
  simp [normGI,gneg,Int.neg_mul,Int.mul_neg]

theorem normGI_i (a : GI) : normGI (gi a) = normGI a := by
  cases a
  simp [normGI,gi,Int.neg_mul,Int.mul_neg,Int.add_comm]

theorem normGI_add_sub (a b : GI) :
    normGI (gadd a b) + normGI (gsub a b) = 2*(normGI a + normGI b) := by
  rcases a with ⟨ar,ai⟩
  rcases b with ⟨br,bi⟩
  simp only [normGI,gadd,gsub,gneg]
  simp only [Int.add_mul,Int.mul_add,Int.neg_mul,Int.mul_neg]
  simp only [Int.mul_comm br ar,Int.mul_comm bi ai]
  omega

theorem normGate_nonH (g : Gate) (h : g ≠ .h) (v : Vec4) :
    normVec (applyGate g v) = normVec v := by
  cases g <;> cases v <;>
    simp_all [normVec,applyGate,normGI_neg,normGI_i] <;> omega

theorem normGate_H (v : Vec4) :
    normVec (applyGate .h v) = 2*normVec v := by
  cases v with
  | mk a b c d =>
    have h1 := normGI_add_sub a b
    have h2 := normGI_add_sub c d
    simp only [normVec,applyGate]
    omega

-- The physical H normalization contributes a squared factor 1/2.
-- Track this as an exact dyadic norm denominator, without a claim
-- of embedding the entire algebra into mathlib's complex field.
def hCount : List Gate → Nat
  | [] => 0
  | g :: gs => (if g = .h then 1 else 0) + hCount gs

theorem normCircuit_scaled (gs : List Gate) (v : Vec4) :
    normVec (applyCircuit gs v) = (2 : Int)^(hCount gs) * normVec v := by
  induction gs with
  | nil => simp [applyCircuit,hCount]
  | cons g gs ih =>
    by_cases hg : g = .h
    · subst g
      rw [applyCircuit,normGate_H,ih]
      simp [hCount, Nat.add_comm 1, Int.pow_succ, Int.mul_assoc, Int.mul_comm, Int.mul_left_comm]
    · rw [applyCircuit,normGate_nonH g hg,ih]
      simp [hCount,hg]

#print axioms normGI_neg
#print axioms normGI_i
#print axioms normGI_add_sub
#print axioms normGate_nonH
#print axioms normGate_H
#print axioms normCircuit_scaled
end QContractResearch

import CircuitSemantics
namespace QContractResearch

-- Exact unnormalized Gaussian model. These inverse laws account for
-- the missing H normalization factor; no complex embedding is claimed.
def twiceGI (a : GI) : GI := gadd a a
def twiceVec (v : Vec4) : Vec4 :=
  ⟨twiceGI v.v00,twiceGI v.v01,twiceGI v.v10,twiceGI v.v11⟩

theorem hadamard_square (v : Vec4) :
    applyGate .h (applyGate .h v) = twiceVec v := by
  cases v
  simp [applyGate, twiceVec, twiceGI, gadd, gsub, gneg, Vec4.mk.injEq, GI.mk.injEq] <;> omega

def inverseGate : Gate → Gate
  | .s => .sdg
  | .sdg => .s
  | g => g

theorem nonH_inverse (g : Gate) (h : g ≠ .h) (v : Vec4) :
    applyGate (inverseGate g) (applyGate g v) = v := by
  cases g <;> cases v <;>
    simp_all [inverseGate, applyGate, gneg, gi, Vec4.mk.injEq, GI.mk.injEq]

theorem twiceGI_injective (a b : GI) (h : twiceGI a = twiceGI b) : a = b := by
  cases a; cases b
  simp [twiceGI, gadd, GI.mk.injEq] at h ⊢
  omega

theorem twiceVec_injective (a b : Vec4) (h : twiceVec a = twiceVec b) : a = b := by
  cases a; cases b
  simp only [twiceVec, Vec4.mk.injEq] at h ⊢
  exact ⟨twiceGI_injective _ _ h.1, twiceGI_injective _ _ h.2.1,
    twiceGI_injective _ _ h.2.2.1, twiceGI_injective _ _ h.2.2.2⟩

theorem gate_injective (g : Gate) (a b : Vec4) (h : applyGate g a = applyGate g b) : a = b := by
  by_cases hg : g = .h
  · subst g
    apply twiceVec_injective
    simpa only [hadamard_square] using congrArg (applyGate .h) h
  · simpa only [nonH_inverse g hg] using congrArg (applyGate (inverseGate g)) h

#print axioms hadamard_square
#print axioms nonH_inverse
#print axioms twiceGI_injective
#print axioms twiceVec_injective
#print axioms gate_injective
end QContractResearch

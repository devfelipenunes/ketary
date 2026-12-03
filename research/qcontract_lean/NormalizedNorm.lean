import NormConservation
namespace QContractResearch

-- Bilinear cross term by polarization, with factor 2 implicit.
-- Norm of a + sqrt(2)b is represented by the pair
-- (||a||²+2||b||², ||a+b||²-||a||²-||b||²).
def addVec (a b : Vec4) : Vec4 :=
  ⟨gadd a.v00 b.v00,gadd a.v01 b.v01,gadd a.v10 b.v10,gadd a.v11 b.v11⟩

theorem gate_add (g : Gate) (a b : Vec4) :
    applyGate g (addVec a b) = addVec (applyGate g a) (applyGate g b) := by
  cases g <;> cases a <;> cases b <;>
    simp [applyGate,addVec,gadd,gsub,gneg,gi,Vec4.mk.injEq,GI.mk.injEq] <;> omega

def crossNorm (a b : Vec4) : Int :=
  normVec (addVec a b) - normVec a - normVec b

theorem crossNorm_H (a b : Vec4) :
    crossNorm (applyGate .h a) (applyGate .h b) = 2*crossNorm a b := by
  unfold crossNorm
  rw [← gate_add,normGate_H,normGate_H,normGate_H]
  omega

theorem crossNorm_nonH (g : Gate) (h : g ≠ .h) (a b : Vec4) :
    crossNorm (applyGate g a) (applyGate g b) = crossNorm a b := by
  unfold crossNorm
  rw [← gate_add,normGate_nonH g h,normGate_nonH g h,normGate_nonH g h]

def quadNorm (v : QuadVec) : Int × Int :=
  (normVec v.a+2*normVec v.b,crossNorm v.a v.b)

theorem quadNorm_H (v : QuadVec) :
    quadNorm (quadGate .h v) = (2*(quadNorm v).1,2*(quadNorm v).2) := by
  cases v
  simp [quadNorm,quadGate,normGate_H,crossNorm_H] <;> omega

theorem quadNorm_nonH (g : Gate) (h : g ≠ .h) (v : QuadVec) :
    quadNorm (quadGate g v) = quadNorm v := by
  cases v
  simp [quadNorm,quadGate,normGate_nonH g h,crossNorm_nonH g h]

#print axioms gate_add
#print axioms crossNorm_H
#print axioms crossNorm_nonH
#print axioms quadNorm_H
#print axioms quadNorm_nonH
end QContractResearch

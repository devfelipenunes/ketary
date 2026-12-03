import Normalization
namespace QContractResearch

-- Exact symbolic amplitudes (a + sqrt(2)*b) / 2^denom.
-- a,b are Gaussian integer vectors. No dependency on floating point.
-- Identification of this algebra with a complex Hilbert space remains
-- a separate embedding theorem.
structure QuadVec where
  a : Vec4
  b : Vec4
  deriving DecidableEq

structure DyadicVec where
  numerator : QuadVec
  denom : Nat
  deriving DecidableEq

def rootScale (v : QuadVec) : QuadVec := ⟨twiceVec v.b,v.a⟩
def doubleQuad (v : QuadVec) : QuadVec := ⟨twiceVec v.a,twiceVec v.b⟩
def quadGate (g : Gate) (v : QuadVec) : QuadVec := ⟨applyGate g v.a,applyGate g v.b⟩
def quadPauli (a : Signed) (v : QuadVec) : QuadVec :=
  ⟨applyWord (encode a) v.a,applyWord (encode a) v.b⟩

theorem rootScale_square (v : QuadVec) :
    rootScale (rootScale v) = doubleQuad v := by
  cases v; rfl

theorem gate_double (g : Gate) (v : Vec4) :
    applyGate g (twiceVec v) = twiceVec (applyGate g v) := by
  cases g <;> cases v <;>
    simp [applyGate,twiceVec,twiceGI,gadd,gsub,gneg,gi,Vec4.mk.injEq,GI.mk.injEq] <;> omega

theorem word_double (w : Word) (v : Vec4) :
    applyWord w (twiceVec v) = twiceVec (applyWord w v) := by
  have hk : w.phase%4=0 ∨ w.phase%4=1 ∨ w.phase%4=2 ∨ w.phase%4=3 := by omega
  rcases w with ⟨xc,xt,zc,zt,k⟩
  rcases hk with hk | hk | hk | hk <;>
    cases xc <;> cases xt <;> cases zc <;> cases zt <;> cases v <;>
      simp [applyWord,twiceVec,twiceGI,gadd,gphase,signIf,gneg,gi,hk,Vec4.mk.injEq,GI.mk.injEq] <;> omega

theorem root_gate_commutes (g : Gate) (v : QuadVec) :
    rootScale (quadGate g v) = quadGate g (rootScale v) := by
  cases v
  simp [rootScale,quadGate,gate_double]

theorem root_pauli_commutes (a : Signed) (v : QuadVec) :
    rootScale (quadPauli a v) = quadPauli a (rootScale v) := by
  cases v
  simp [rootScale,quadPauli,word_double]

-- H/sqrt(2) = sqrt(2) H/2; all other Clifford matrices integral.
def normalizedGate (g : Gate) (v : DyadicVec) : DyadicVec :=
  if g = .h then ⟨rootScale (quadGate g v.numerator),v.denom+1⟩
  else ⟨quadGate g v.numerator,v.denom⟩

def normalizedPauli (a : Signed) (v : DyadicVec) : DyadicVec :=
  ⟨quadPauli a v.numerator,v.denom⟩

theorem quad_intertwine (g : Gate) (a : Signed) (v : QuadVec) :
    quadGate g (quadPauli (propagate g a) v) =
      quadPauli a (quadGate g v) := by
  cases v
  simp [quadGate,quadPauli,local_vector_intertwine]

theorem normalized_intertwine (g : Gate) (a : Signed) (v : DyadicVec) :
    normalizedGate g (normalizedPauli (propagate g a) v) =
      normalizedPauli a (normalizedGate g v) := by
  by_cases h : g = .h
  · simp [normalizedGate,normalizedPauli,h,quad_intertwine,root_pauli_commutes]
  · simp [normalizedGate,normalizedPauli,h,quad_intertwine]

def normalizedCircuit : List Gate → DyadicVec → DyadicVec
  | [],v => v
  | g :: gs,v => normalizedGate g (normalizedCircuit gs v)

theorem normalized_circuit_intertwine (gs : List Gate) (a : Signed) (v : DyadicVec) :
    normalizedCircuit gs (normalizedPauli (walk gs a) v) =
      normalizedPauli a (normalizedCircuit gs v) := by
  induction gs generalizing a with
  | nil => rfl
  | cons g gs ih =>
    simp only [normalizedCircuit,walk]
    rw [ih (propagate g a),normalized_intertwine]

theorem normalized_certificate_sound (gs : List Gate) (a goal : Signed)
    (budget : Nat) (cert : Certificate) (h : checkCertificate gs a goal budget cert = true)
    (v : DyadicVec) :
    normalizedCircuit gs (normalizedPauli goal v) =
      normalizedPauli a (normalizedCircuit gs v) := by
  rw [← certificate_sound gs a goal budget cert h]
  exact normalized_circuit_intertwine gs a v

#print axioms rootScale_square
#print axioms gate_double
#print axioms word_double
#print axioms root_gate_commutes
#print axioms root_pauli_commutes
#print axioms quad_intertwine
#print axioms normalized_intertwine
#print axioms normalized_circuit_intertwine
#print axioms normalized_certificate_sound
end QContractResearch

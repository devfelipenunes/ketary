import CertificateSoundness

namespace QContractResearch

-- All Gaussian-integer vectors, not merely the four basis vectors.
-- The fixed two-wire model uses unnormalized H; normalization and
-- embedding in arbitrary-width complex Hilbert spaces remain separate.
set_option maxHeartbeats 100000000 in
set_option maxRecDepth 4096 in
theorem local_vector_intertwine (g : Gate) (a : Signed) (v : Vec4) :
    applyGate g (applyWord (encode (propagate g a)) v) =
      applyWord (encode a) (applyGate g v) := by
  cases v with
  | mk v00 v01 v10 v11 =>
    cases a with
    | mk xc xt zc zt negative =>
      cases g <;> cases xc <;> cases xt <;> cases zc <;> cases zt <;> cases negative <;>
        simp [applyGate, applyWord, encode, propagate, bit, signIf, gphase,
          gadd, gsub, gneg, gi, Vec4.mk.injEq, GI.mk.injEq] <;> omega

-- The head of this list is the last gate executed by the forward circuit.
def applyCircuit (steps : List Gate) (v : Vec4) : Vec4 :=
  match steps with
  | [] => v
  | g :: gs => applyGate g (applyCircuit gs v)

theorem circuit_intertwine (steps : List Gate) (a : Signed) (v : Vec4) :
    applyCircuit steps (applyWord (encode (walk steps a)) v) =
      applyWord (encode a) (applyCircuit steps v) := by
  induction steps generalizing a with
  | nil => rfl
  | cons g gs ih =>
    simp only [walk, applyCircuit]
    rw [ih (propagate g a), local_vector_intertwine]

-- Accepted typed certificate establishes the matrix intertwining property
-- for every vector and every finite list in the admitted local alphabet.
theorem certificate_matrix_sound (steps : List Gate) (start goal : Signed)
    (budget : Nat) (cert : Certificate)
    (h : checkCertificate steps start goal budget cert = true) (v : Vec4) :
    applyCircuit steps (applyWord (encode goal) v) =
      applyWord (encode start) (applyCircuit steps v) := by
  have heq := certificate_sound steps start goal budget cert h
  rw [← heq]
  exact circuit_intertwine steps start v

theorem zero_basis_fixed (a : Signed)
    (hx : a.xc = false) (ht : a.xt = false) (hs : a.negative = false) :
    applyWord (encode a) (basisVec false false) = basisVec false false := by
  cases a with
  | mk xc xt zc zt negative =>
    simp at hx ht hs
    subst xc
    subst xt
    subst negative
    cases zc <;> cases zt <;> decide

-- Separate zero-input state-eigen semantics from all-input transitions.
theorem certificate_state_eigen (steps : List Gate) (start goal : Signed)
    (budget : Nat) (cert : Certificate)
    (h : checkCertificate steps start goal budget cert = true)
    (hx : goal.xc = false) (ht : goal.xt = false) (hs : goal.negative = false) :
    applyWord (encode start) (applyCircuit steps (basisVec false false)) =
      applyCircuit steps (basisVec false false) := by
  have hm := certificate_matrix_sound steps start goal budget cert h (basisVec false false)
  rw [zero_basis_fixed goal hx ht hs] at hm
  exact hm.symm

theorem accepted_trace_length (steps : List Gate) (start : Signed) (states : List Signed)
    (goal : Signed) (h : checkSteps steps start states goal = true) :
    states.length = steps.length := by
  induction steps generalizing start states with
  | nil =>
    cases states with
    | nil => rfl
    | cons y ys => simp [checkSteps] at h
  | cons g gs ih =>
    cases states with
    | nil => simp [checkSteps] at h
    | cons y ys =>
      have hh : propagate g start = y ∧ checkSteps gs y ys goal = true := by
        simpa [checkSteps, Bool.and_eq_true] using h
      simp [ih y ys hh.2]

theorem certificate_trace_bound (steps : List Gate) (start goal : Signed)
    (budget : Nat) (cert : Certificate)
    (h : checkCertificate steps start goal budget cert = true) :
    cert.states.length ≤ budget := by
  have hh : (cert.steps = steps ∧ cert.start = start ∧ cert.goal = goal ∧ steps.length ≤ budget) ∧
      checkSteps steps start cert.states goal = true := by
    simpa [checkCertificate, Bool.and_eq_true] using h
  rw [accepted_trace_length steps start cert.states goal hh.2]
  exact hh.1.2.2.2

#print axioms local_vector_intertwine
#print axioms circuit_intertwine
#print axioms certificate_matrix_sound
#print axioms zero_basis_fixed
#print axioms certificate_state_eigen
#print axioms accepted_trace_length
#print axioms certificate_trace_bound

end QContractResearch

import CertificateSoundness

namespace QContractResearch

-- Symbolic Gaussian-integer vector theorem. Unlike the earlier basis test,
-- the eight integer coordinates below are arbitrary. H remains unnormalized.
set_option maxHeartbeats 60000000 in
set_option maxRecDepth 4096 in
theorem local_vector_intertwine (g : Gate) (a : Signed) (v : Vec4) :
    applyGate g (applyWord (encode (propagate g a)) v) =
      applyWord (encode a) (applyGate g v) := by
  cases a with
  | mk xc xt zc zt negative =>
    cases v with
    | mk v00 v01 v10 v11 =>
      cases v00
      cases v01
      cases v10
      cases v11
      cases g <;> cases xc <;> cases xt <;> cases zc <;> cases zt <;>
        cases negative <;>
        simp [applyGate, applyWord, encode, propagate, signIf, bit,
          gphase, gadd, gsub, gneg, gi, Vec4.mk.injEq, GI.mk.injEq] <;> omega

-- The list is the backward order, matching wide_clifford.image.
-- Mathematical action applies the tail before the head.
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
    change applyGate g (applyCircuit gs (applyWord (encode (walk gs (propagate g a))) v)) =
      applyWord (encode a) (applyGate g (applyCircuit gs v))
    rw [ih (propagate g a)]
    exact local_vector_intertwine g a (applyCircuit gs v)

-- Connect actual checker acceptance to the circuit-action relation.
-- No claim about a decoder, arbitrary-width embedding or Python refinement.
theorem certificate_circuit_sound (steps : List Gate) (start goal : Signed)
    (budget : Nat) (cert : Certificate) (v : Vec4)
    (h : checkCertificate steps start goal budget cert = true) :
    applyCircuit steps (applyWord (encode goal) v) =
      applyWord (encode start) (applyCircuit steps v) := by
  have hw := certificate_sound steps start goal budget cert h
  rw [← hw]
  exact circuit_intertwine steps start v

theorem checkSteps_length (steps : List Gate) (start : Signed)
    (states : List Signed) (goal : Signed)
    (h : checkSteps steps start states goal = true) :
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

theorem certificate_reject_wrong_length (steps : List Gate) (start goal : Signed)
    (budget : Nat) (cert : Certificate) (h : cert.states.length ≠ steps.length) :
    checkCertificate steps start goal budget cert = false := by
  cases hc : checkCertificate steps start goal budget cert with
  | false => rfl
  | true =>
    have hh : (cert.steps = steps ∧ cert.start = start ∧ cert.goal = goal ∧ steps.length ≤ budget) ∧
        checkSteps steps start cert.states goal = true := by
      simpa [checkCertificate, Bool.and_eq_true] using hc
    exact False.elim (h (checkSteps_length steps start cert.states goal hh.2))

theorem certificate_reject_budget (steps : List Gate) (start goal : Signed)
    (budget : Nat) (cert : Certificate) (h : budget < steps.length) :
    checkCertificate steps start goal budget cert = false := by
  cases hc : checkCertificate steps start goal budget cert with
  | false => rfl
  | true =>
    have hb := (certificate_binding steps start goal budget cert hc).2.2.2
    omega

#print axioms local_vector_intertwine
#print axioms circuit_intertwine
#print axioms certificate_circuit_sound
#print axioms checkSteps_length
#print axioms certificate_reject_wrong_length
#print axioms certificate_reject_budget

end QContractResearch

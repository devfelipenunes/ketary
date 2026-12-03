import CircuitSemantics

namespace QContractResearch

-- Reuse the canonical circuit semantics; reject malformed lengths and
-- insufficient budgets without introducing a second propagation model.
theorem certificate_reject_wrong_length (steps : List Gate) (start goal : Signed)
    (budget : Nat) (cert : Certificate) (h : cert.states.length ≠ steps.length) :
    checkCertificate steps start goal budget cert = false := by
  cases hc : checkCertificate steps start goal budget cert with
  | false => rfl
  | true =>
    have hh : (cert.steps = steps ∧ cert.start = start ∧ cert.goal = goal ∧ steps.length ≤ budget) ∧
        checkSteps steps start cert.states goal = true := by
      simpa [checkCertificate, Bool.and_eq_true] using hc
    exact False.elim (h (accepted_trace_length steps start cert.states goal hh.2))

theorem certificate_reject_budget (steps : List Gate) (start goal : Signed)
    (budget : Nat) (cert : Certificate) (h : budget < steps.length) :
    checkCertificate steps start goal budget cert = false := by
  cases hc : checkCertificate steps start goal budget cert with
  | false => rfl
  | true =>
    have hb := (certificate_binding steps start goal budget cert hc).2.2.2
    omega

#print axioms certificate_reject_wrong_length
#print axioms certificate_reject_budget

end QContractResearch

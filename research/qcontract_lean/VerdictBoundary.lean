import PackedCertificate
namespace QContractResearch

-- Replay validity is separate from a claim's PASS/FAIL verdict.
-- Check the terminal image from the witness, not the claimed goal.
-- This is the typed semantic stage after identity/JSON admission.
def replayVerdict {n : Nat} (ops : List (WideOp n)) (a claimed terminal : Packed)
    (states : List Packed) (budget : Nat) (verdict : Bool) : Bool :=
  checkPackedCertificate ops a terminal states budget &&
    (packedEq terminal claimed == verdict)

theorem replayVerdict_sound {n : Nat} (ops : List (WideOp n)) (a claimed terminal : Packed)
    (states : List Packed) (budget : Nat) (verdict : Bool)
    (h : replayVerdict ops a claimed terminal states budget verdict = true) :
    packedWalk ops a = terminal ∧ (packedEq terminal claimed = verdict) ∧ ops.length ≤ budget := by
  have hh : checkPackedCertificate ops a terminal states budget = true ∧
      packedEq terminal claimed = verdict := by
    simpa [replayVerdict,Bool.and_eq_true] using h
  have hc : ops.length ≤ budget ∧ checkPackedTrace ops a states terminal = true := by
    simpa [checkPackedCertificate,Bool.and_eq_true] using hh.1
  exact ⟨checkPackedTrace_sound ops a states terminal hc.2,hh.2,hc.1⟩

theorem replayPass_sound {n : Nat} (ops : List (WideOp n)) (a claimed terminal : Packed)
    (states : List Packed) (budget : Nat)
    (h : replayVerdict ops a claimed terminal states budget true = true) :
    wideWalk ops (unpack a) = unpack claimed := by
  have hs := replayVerdict_sound ops a claimed terminal states budget true h
  have he := packedEq_sound terminal claimed hs.2.1
  rw [← packedWalk_refines,hs.1,he]

theorem replayFail_packed_sound {n : Nat} (ops : List (WideOp n)) (a claimed terminal : Packed)
    (states : List Packed) (budget : Nat)
    (h : replayVerdict ops a claimed terminal states budget false = true) :
    packedWalk ops a ≠ claimed := by
  have hs := replayVerdict_sound ops a claimed terminal states budget false h
  rw [hs.1]
  intro he
  rw [he,packedEq_refl] at hs
  simp at hs

-- A FAIL on arbitrary packed naturals does not by itself prove a
-- difference after truncating to Fin n; need admitted bounded masks.
theorem replayVerdict_complete {n : Nat} (ops : List (WideOp n)) (a claimed : Packed)
    (budget : Nat) (h : ops.length ≤ budget) :
    replayVerdict ops a claimed (packedWalk ops a) (packedTrace ops a) budget
      (packedEq (packedWalk ops a) claimed) = true := by
  simp [replayVerdict,packedCertificate_complete ops a budget h]

#print axioms replayVerdict_sound
#print axioms replayPass_sound
#print axioms replayFail_packed_sound
#print axioms replayVerdict_complete
end QContractResearch

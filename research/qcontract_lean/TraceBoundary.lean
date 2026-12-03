import MaskBoundary
namespace QContractResearch

-- Typed trace decoding after JSON parsing. Parser identity, canonical
-- bytes and digest calculation are not included in this theorem.
def decodeRows (n : Nat) : List RawMask → Option (List (WidePauli n))
  | [] => some []
  | r :: rs => do
    let a ← decodeRaw n r
    let decoded ← decodeRows n rs
    pure (a :: decoded)

theorem decodeRows_length (n : Nat) (rs : List RawMask) (decoded : List (WidePauli n))
    (h : decodeRows n rs = some decoded) : rs.length = decoded.length := by
  induction rs generalizing decoded with
  | nil => simp [decodeRows] at h; subst decoded; rfl
  | cons r rs ih =>
    cases hd : decodeRaw n r with
    | none => simp [decodeRows,hd] at h
    | some a =>
      cases ht : decodeRows n rs with
      | none => simp [decodeRows,hd,ht] at h
      | some bs =>
        simp [decodeRows,hd,ht] at h
        subst decoded
        simp [ih bs ht]

def checkRawTrace {n : Nat} (steps : List (WideOp n)) (a goal : WidePauli n)
    (rows : List RawMask) (budget : Nat) : Bool :=
  match decodeRows n rows with
  | none => false
  | some states => checkWideCertificate steps a goal states budget

theorem rawTrace_sound {n : Nat} (steps : List (WideOp n)) (a goal : WidePauli n)
    (rows : List RawMask) (budget : Nat)
    (h : checkRawTrace steps a goal rows budget = true) :
    wideWalk steps a = goal ∧ rows.length = steps.length ∧ rows.length ≤ budget := by
  cases hd : decodeRows n rows with
  | none => simp [checkRawTrace,hd] at h
  | some states =>
    have hc : checkWideCertificate steps a goal states budget = true := by
      simpa [checkRawTrace,hd] using h
    have hs := wideCertificate_sound steps a goal states budget hc
    rw [decodeRows_length n rows states hd]
    exact hs

theorem rawTrace_reject_bad_head {n : Nat} (steps : List (WideOp n))
    (a goal : WidePauli n) (r : RawMask) (rs : List RawMask) (budget : Nat)
    (h : decodeRaw n r = none) :
    checkRawTrace steps a goal (r :: rs) budget = false := by
  simp [checkRawTrace,decodeRows,h]

#print axioms decodeRows_length
#print axioms rawTrace_sound
#print axioms rawTrace_reject_bad_head
end QContractResearch

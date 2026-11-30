import WideModel
import LocalPauli
import ExactLocal

namespace QContractConnected
open QContractWideModel
-- The finite-width encoding is injective for equal-length Boolean words.
theorem encode_injective (xs ys : List Bool) (hl : xs.length = ys.length)
    (he : encodeBits xs = encodeBits ys) : xs = ys := by
  induction xs generalizing ys with
  | nil =>
    cases ys with
    | nil => rfl
    | cons b bs => simp at hl
  | cons a as ih =>
    cases ys with
    | nil => simp at hl
    | cons b bs =>
      have len : as.length = bs.length := by simpa using hl
      cases a <;> cases b <;> simp [encodeBits] at he
      · have tail : as = bs := ih bs len (by omega)
        simp [tail]
      · omega
      · omega
      · have tail : as = bs := ih bs len (by omega)
        simp [tail]

def project {n : Nat} (a : Wide n) (c t : Fin n) : QContractResearch.Signed :=
  ⟨a.x c,a.x t,a.z c,a.z t,a.neg⟩

-- Connect arbitrary-width H/CX to the previously audited two-wire semantics.
theorem project_h {n : Nat} (a : Wide n) (c t : Fin n) (h : c ≠ t) :
    project (hGate a c) c t = QContractResearch.propagate .h (project a c t) := by
  have ht : t ≠ c := Ne.symm h
  simp [project,hGate,writeBit,QContractResearch.propagate,ht]
theorem project_cx {n : Nat} (a : Wide n) (c t : Fin n) (h : c ≠ t) :
    project (cxGate a c t) c t = QContractResearch.propagate .cx (project a c t) := by
  have ht : t ≠ c := Ne.symm h
  simp [project,cxGate,writeBit,QContractResearch.propagate,h,ht]

open QContractExactLocal
def entry (m : Mat) (r c : Bool) : G :=
  if r then (if c then m.d else m.c) else (if c then m.b else m.a)
-- Tensor product entries, control wire first, target wire second.
def tensorEntry (a : QContractResearch.Signed) (rc rt cc ct : Bool) : G :=
  gm (entry (pauli a.xc a.zc a.negative) rc cc)
     (entry (pauli a.xt a.zt false) rt ct)
-- CX is a real self-inverse permutation, so conjugation permutes both indices.
def cxEntry (a : QContractResearch.Signed) (rc rt cc ct : Bool) : G :=
  tensorEntry a rc (Bool.xor rt rc) cc (Bool.xor ct cc)
theorem exact_cx_entry (a : QContractResearch.Signed) (rc rt cc ct : Bool) :
    cxEntry a rc rt cc ct =
      tensorEntry (QContractResearch.propagate .cx a) rc rt cc ct := by
  cases a with
  | mk xc xt zc zt neg =>
    cases xc <;> cases xt <;> cases zc <;> cases zt <;> cases neg <;>
    cases rc <;> cases rt <;> cases cc <;> cases ct <;> decide
theorem cx_permutation_inverse (c t : Bool) :
    Bool.xor (Bool.xor t c) c = t := by
  cases c <;> cases t <;> decide

-- Compose the decoded trace guarantee with a typed identity guard.
structure Evidence (K : Type) where
  key : K
  trace : List QContractResearch.Signed
def checkBound {K : Type} [DecidableEq K] (expected : K)
    (gs : List QContractResearch.Gate) (start goal : QContractResearch.Signed)
    (e : Evidence K) : Bool :=
  decide (e.key = expected) && QContractResearch.signedCheck gs start e.trace goal
theorem bound_trace_sound {K : Type} [DecidableEq K] (expected : K)
    (gs : List QContractResearch.Gate) (start goal : QContractResearch.Signed)
    (e : Evidence K) (h : checkBound expected gs start goal e = true) :
    e.key = expected ∧ QContractResearch.signedEval gs start = goal := by
  have hh : e.key = expected ∧ QContractResearch.signedCheck gs start e.trace goal = true := by
    simpa [checkBound,Bool.and_eq_true] using h
  exact ⟨hh.1,QContractResearch.signed_replay_sound gs start e.trace goal hh.2⟩

#print axioms encode_injective
#print axioms project_h
#print axioms project_cx
#print axioms exact_cx_entry
#print axioms cx_permutation_inverse
#print axioms bound_trace_sound
end QContractConnected

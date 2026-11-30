import LocalPauli
namespace QContractGeneratorReplay
open QContractResearch
-- Decoding only accepts one of the two signed Hermitian encodings.
def decode (w : Word) : Option Signed :=
  let p : Signed := ⟨w.xc,w.xt,w.zc,w.zt,false⟩
  let m := negate p
  if encode p = w then some p else if encode m = w then some m else none
theorem decode_encode (a : Signed) : decode (encode a) = some a := by
  cases a with
  | mk xc xt zc zt negative =>
    cases xc <;> cases xt <;> cases zc <;> cases zt <;> cases negative <;> decide
def generatorStep (g : Gate) (a : Signed) : Option Signed := decode (generated g a)
theorem generator_agrees (g : Gate) (a : Signed) :
    generatorStep g a = some (propagate g a) := by
  unfold generatorStep
  rw [local_generator_agreement,decode_encode]
def generatorCheck : List Gate → Signed → List Signed → Signed → Bool
  | [], a, [], goal => decide (a = goal)
  | g :: gs, a, b :: bs, goal =>
    decide (generatorStep g a = some b) && generatorCheck gs b bs goal
  | _, _, _, _ => false
theorem generator_check_agrees (gs : List Gate) (a : Signed) (tr : List Signed) (goal : Signed) :
    generatorCheck gs a tr goal = signedCheck gs a tr goal := by
  induction gs generalizing a tr with
  | nil => cases tr <;> rfl
  | cons g gs ih =>
    cases tr with
    | nil => rfl
    | cons b bs => simp [generatorCheck,signedCheck,generator_agrees,ih]
theorem generator_sound (gs : List Gate) (a : Signed) (tr : List Signed) (goal : Signed)
    (h : generatorCheck gs a tr goal = true) : signedEval gs a = goal := by
  rw [generator_check_agrees] at h
  exact signed_replay_sound gs a tr goal h
theorem generator_complete (gs : List Gate) (a : Signed) :
    generatorCheck gs a (signedTrace gs a) (signedEval gs a) = true := by
  rw [generator_check_agrees]
  exact signed_replay_complete gs a
#print axioms decode_encode
#print axioms generator_agrees
#print axioms generator_check_agrees
#print axioms generator_sound
#print axioms generator_complete
end QContractGeneratorReplay

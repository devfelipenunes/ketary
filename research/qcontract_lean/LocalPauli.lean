import Lean
namespace QContractResearch

-- Fixed two-wire local model: i^phase X^x Z^z.
-- This does not assert a complex-matrix representation theorem.
inductive Gate where
  | h | s | sdg | x | z | cx
  deriving DecidableEq, Repr

structure Signed where
  xc : Bool
  xt : Bool
  zc : Bool
  zt : Bool
  negative : Bool
  deriving DecidableEq, Repr

structure Word where
  xc : Bool
  xt : Bool
  zc : Bool
  zt : Bool
  phase : Nat
  deriving DecidableEq, Repr

def bit (b : Bool) : Nat := if b then 1 else 0

def encode (a : Signed) : Word :=
  ⟨a.xc, a.xt, a.zc, a.zt,
    (bit (a.xc && a.zc) + bit (a.xt && a.zt) + 2 * bit a.negative) % 4⟩

def mul (a b : Word) : Word :=
  ⟨Bool.xor a.xc b.xc, Bool.xor a.xt b.xt,
   Bool.xor a.zc b.zc, Bool.xor a.zt b.zt,
   (a.phase + b.phase + 2 * (bit (a.zc && b.xc) + bit (a.zt && b.xt))) % 4⟩

def propagate (g : Gate) (a : Signed) : Signed :=
  match g with
  | .h => ⟨a.zc, a.xt, a.xc, a.zt, Bool.xor a.negative (a.xc && a.zc)⟩
  | .s => ⟨a.xc, a.xt, Bool.xor a.zc a.xc, a.zt,
             Bool.xor a.negative (a.xc && !a.zc)⟩
  | .sdg => ⟨a.xc, a.xt, Bool.xor a.zc a.xc, a.zt,
               Bool.xor a.negative (a.xc && a.zc)⟩
  | .x => {a with negative := Bool.xor a.negative a.zc}
  | .z => {a with negative := Bool.xor a.negative a.xc}
  | .cx => ⟨a.xc, Bool.xor a.xt a.xc, Bool.xor a.zc a.zt, a.zt,
              Bool.xor a.negative (a.xc && a.zt && !(Bool.xor a.xt a.zc))⟩

def genXc : Gate → Word
  | .h => ⟨false,false,true,false,0⟩
  | .s => ⟨true,false,true,false,3⟩
  | .sdg => ⟨true,false,true,false,1⟩
  | .z => ⟨true,false,false,false,2⟩
  | .cx => ⟨true,true,false,false,0⟩
  | _ => ⟨true,false,false,false,0⟩

def genZc : Gate → Word
  | .h => ⟨true,false,false,false,0⟩
  | .x => ⟨false,false,true,false,2⟩
  | _ => ⟨false,false,true,false,0⟩

def genZt : Gate → Word
  | .cx => ⟨false,false,true,true,0⟩
  | _ => ⟨false,false,false,true,0⟩

def generated (g : Gate) (a : Signed) : Word :=
  let init : Word := ⟨false,false,false,false,(encode a).phase⟩
  let v1 := if a.xc then mul init (genXc g) else init
  let v2 := if a.xt then mul v1 ⟨false,true,false,false,0⟩ else v1
  let v3 := if a.zc then mul v2 (genZc g) else v2
  if a.zt then mul v3 (genZt g) else v3

-- Kernel reduction checks all local signed Pauli inputs. Not native_decide.
theorem local_generator_agreement (g : Gate) (a : Signed) :
    generated g a = encode (propagate g a) := by
  cases a with
  | mk xc xt zc zt negative =>
    cases g <;> cases xc <;> cases xt <;> cases zc <;> cases zt <;> cases negative <;> decide

def gateName : Gate → String
  | .h => "h" | .s => "s" | .sdg => "sdg" | .x => "x" | .z => "z" | .cx => "cx"

def bits (a : Signed) : String :=
  s!"{bit a.xc + 2 * bit a.xt},{bit a.zc + 2 * bit a.zt},{bit a.negative}"

def exportFixtures : IO Unit := do
  for g in [Gate.h, .s, .sdg, .x, .z, .cx] do
    for xc in [false,true] do
      for xt in [false,true] do
        for zc in [false,true] do
          for zt in [false,true] do
            for neg in [false,true] do
              let a : Signed := ⟨xc,xt,zc,zt,neg⟩
              IO.println s!"PAULI_ROW,{gateName g},{bits a},{bits (propagate g a)}"

#eval exportFixtures
#print axioms local_generator_agreement
-- L04–L07: finite signed Pauli algebra and decoded replay, not JSON refinement.
def negate (a : Signed) : Signed := {a with negative := !a.negative}
def inverseGate : Gate → Gate
  | .s => .sdg
  | .sdg => .s
  | g => g
theorem negate_propagate (g : Gate) (a : Signed) :
    propagate g (negate a) = negate (propagate g a) := by
  cases a with
  | mk xc xt zc zt negative =>
    cases g <;> cases xc <;> cases xt <;> cases zc <;> cases zt <;> cases negative <;> decide
theorem inverse_roundtrip (g : Gate) (a : Signed) :
    propagate (inverseGate g) (propagate g a) = a := by
  cases a with
  | mk xc xt zc zt negative =>
    cases g <;> cases xc <;> cases xt <;> cases zc <;> cases zt <;> cases negative <;> decide
theorem two_step_generator_agreement (g h : Gate) (a : Signed) :
    generated h (propagate g a) = encode (propagate h (propagate g a)) :=
  local_generator_agreement h (propagate g a)
def signedEval : List Gate → Signed → Signed
  | [], a => a
  | g :: gs, a => signedEval gs (propagate g a)
theorem signed_append (gs hs : List Gate) (a : Signed) :
    signedEval (gs ++ hs) a = signedEval hs (signedEval gs a) := by
  induction gs generalizing a with
  | nil => rfl
  | cons g gs ih => simpa [signedEval] using ih (propagate g a)
theorem signed_negation (gs : List Gate) (a : Signed) :
    signedEval gs (negate a) = negate (signedEval gs a) := by
  induction gs generalizing a with
  | nil => rfl
  | cons g gs ih => simp [signedEval, negate_propagate, ih]
structure Link where
  width : Nat
  before : Signed
  after : Signed
def admitPair (a b : Link) : Bool :=
  decide (a.width = b.width ∧ a.after = b.before)
theorem pair_admission_sound (a b : Link) (h : admitPair a b = true) :
    a.width = b.width ∧ a.after = b.before := by
  simpa [admitPair] using h
def signedTrace : List Gate → Signed → List Signed
  | [], _ => []
  | g :: gs, a => let b := propagate g a; b :: signedTrace gs b
def signedCheck : List Gate → Signed → List Signed → Signed → Bool
  | [], a, [], goal => decide (a = goal)
  | g :: gs, a, b :: bs, goal => decide (propagate g a = b) && signedCheck gs b bs goal
  | _, _, _, _ => false
theorem signed_replay_sound (gs : List Gate) (a : Signed) (trace : List Signed) (goal : Signed)
    (h : signedCheck gs a trace goal = true) : signedEval gs a = goal := by
  induction gs generalizing a trace with
  | nil =>
    cases trace with
    | nil => simpa [signedCheck, signedEval] using h
    | cons b bs => simp [signedCheck] at h
  | cons g gs ih =>
    cases trace with
    | nil => simp [signedCheck] at h
    | cons b bs =>
      have hh : propagate g a = b ∧ signedCheck gs b bs goal = true := by
        simpa [signedCheck, Bool.and_eq_true] using h
      simpa [signedEval, hh.1] using ih b bs hh.2
theorem signed_replay_complete (gs : List Gate) (a : Signed) :
    signedCheck gs a (signedTrace gs a) (signedEval gs a) = true := by
  induction gs generalizing a with
  | nil => simp [signedCheck, signedTrace, signedEval]
  | cons g gs ih => simp [signedCheck, signedTrace, signedEval, ih]
def pairRow (g h : Gate) (a : Signed) : String :=
  s!"PAIR_ROW,{gateName g},{gateName h},{bits a},{bits (propagate g a)},{bits (signedEval [g,h] a)}"
def exportPairs : IO Unit := do
  for g in [Gate.h, .s, .sdg, .x, .z, .cx] do
    for h in [Gate.h, .s, .sdg, .x, .z, .cx] do
      for xc in [false,true] do
        for xt in [false,true] do
          for zc in [false,true] do
            for zt in [false,true] do
              for neg in [false,true] do
                IO.println (pairRow g h ⟨xc,xt,zc,zt,neg⟩)
#eval exportPairs
#print axioms negate_propagate
#print axioms inverse_roundtrip
#print axioms two_step_generator_agreement
#print axioms signed_append
#print axioms signed_negation
#print axioms pair_admission_sound
#print axioms signed_replay_sound
#print axioms signed_replay_complete
end QContractResearch

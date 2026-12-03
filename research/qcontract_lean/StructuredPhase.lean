import Lean
namespace QContractResearch

-- T = diag(1, omega), omega^8 = 1. For a monomial Pauli action,
-- conjugation adds input phase minus output phase at one coordinate.
-- This is exact exponent arithmetic, not a complex field embedding.
def tDelta (k : Nat) (x b : Bool) : Nat :=
  if x then (if b then (8-k%8)%8 else k%8) else 0

theorem diagonal_no_flip (k : Nat) (b : Bool) : tDelta k false b = 0 := by
  rfl

theorem tDelta_residue (k : Nat) (x b : Bool) :
    tDelta (k%8) x b = tDelta k x b := by
  cases x <;> cases b <;> simp [tDelta, Nat.mod_mod]

theorem tDelta_parity (k : Nat) (x b : Bool) :
    tDelta k x b % 2 = if x then k%2 else 0 := by
  cases x <;> cases b <;> simp [tDelta] <;> omega

-- Pauli phases are even powers of omega. An odd T residue on an X/Y
-- coordinate cannot preserve the Pauli monomial phase alphabet.
theorem odd_flip_nonPauli (k : Nat) (b : Bool) (h : k%2 = 1) (p : Nat) :
    (2*p + tDelta k true b)%2 = 1 := by
  have hd := tDelta_parity k true b
  simp at hd
  omega

theorem even_T_reduces_S (k : Nat) (x b : Bool) (h : k%2 = 0) :
    tDelta k x b = tDelta (2*((k%8)/2)) x b := by
  have he : 2*((k%8)/2) = k%8 := by omega
  rw [he,tDelta_residue]

-- All residues and local input/output flip cases as executable fixtures.
def exportPhase : IO Unit := do
  for k in List.range 8 do
    for x in [false,true] do
      for b in [false,true] do
        IO.println s!"T_PHASE,{k},{x},{b},{tDelta k x b}"
#eval exportPhase

#print axioms diagonal_no_flip
#print axioms tDelta_residue
#print axioms tDelta_parity
#print axioms odd_flip_nonPauli
#print axioms even_T_reduces_S
end QContractResearch

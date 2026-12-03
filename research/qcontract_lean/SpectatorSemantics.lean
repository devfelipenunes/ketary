import WidePauli

namespace QContractResearch

-- Spectator Pauli factors in the exact Gaussian-integer model.
-- A factorized Pauli action is defined relative to a selected wire pair.
-- Equality to one canonical pair-independent global action is a separate
-- theorem, not assumed here.

def phaseVec (k : Nat) (v : Vec4) : Vec4 :=
  ⟨gphase k v.v00,gphase k v.v01,gphase k v.v10,gphase k v.v11⟩

theorem gate_phase_commutes (g : Gate) (k : Nat) (v : Vec4) :
    applyGate g (phaseVec k v) = phaseVec k (applyGate g v) := by
  have hk : k % 4 = 0 ∨ k % 4 = 1 ∨ k % 4 = 2 ∨ k % 4 = 3 := by omega
  rcases hk with hk | hk | hk | hk <;>
    cases g <;> cases v <;>
    simp [applyGate, phaseVec, gphase, hk, gadd, gsub, gneg, gi,
      Vec4.mk.injEq, GI.mk.injEq] <;> omega

theorem pick_phase (k : Nat) (v : Vec4) (c t : Bool) :
    pick (phaseVec k v) c t = gphase k (pick v c t) := by
  cases c <;> cases t <;> rfl

def spectatorMask {n : Nat} (p : WirePair n) (f : Fin n → Bool) :
    Fin n → Bool :=
  fun i => if i = p.c ∨ i = p.t then false else f i

def spectatorX {n : Nat} (p : WirePair n) (a : WidePauli n) := spectatorMask p a.x
def spectatorZ {n : Nat} (p : WirePair n) (a : WidePauli n) := spectatorMask p a.z

def spectatorBasis {n : Nat} (p : WirePair n) (a : WidePauli n)
    (b : Fin n → Bool) : Fin n → Bool :=
  fun i => Bool.xor (b i) (spectatorX p a i)

def exponentSum {n : Nat} (x z b : Fin n → Bool) : Nat :=
  (List.finRange n).foldl
    (fun acc i => acc + bit (x i && z i) + 2 * bit (z i && Bool.xor (b i) (x i))) 0

def spectatorPhase {n : Nat} (p : WirePair n) (a : WidePauli n)
    (b : Fin n → Bool) : Nat :=
  exponentSum (spectatorX p a) (spectatorZ p a) (setPair p b false false)

def spectatorAction {n : Nat} (p : WirePair n) (a : WidePauli n)
    (v : WideVec n) : WideVec n :=
  fun b => gphase (spectatorPhase p a b) (v (spectatorBasis p a b))

theorem spectatorBasis_control {n : Nat} (p : WirePair n) (a : WidePauli n)
    (b : Fin n → Bool) : spectatorBasis p a b p.c = b p.c := by
  simp [spectatorBasis, spectatorX, spectatorMask]

theorem spectatorBasis_target {n : Nat} (p : WirePair n) (a : WidePauli n)
    (b : Fin n → Bool) : spectatorBasis p a b p.t = b p.t := by
  simp [spectatorBasis, spectatorX, spectatorMask]

theorem spectatorBasis_setPair {n : Nat} (p : WirePair n) (a : WidePauli n)
    (b : Fin n → Bool) (c t : Bool) :
    spectatorBasis p a (setPair p b c t) =
      setPair p (spectatorBasis p a b) c t := by
  funext i
  by_cases hc : i = p.c
  · subst i
    simp [spectatorBasis_control, setPair_control]
  · by_cases ht : i = p.t
    · subst i
      simp [spectatorBasis_target, setPair_target]
    · simp [spectatorBasis, setPair_spectator, hc, ht]

theorem spectatorPhase_setPair {n : Nat} (p : WirePair n) (a : WidePauli n)
    (b : Fin n → Bool) (c t : Bool) :
    spectatorPhase p a (setPair p b c t) = spectatorPhase p a b := by
  simp [spectatorPhase, setPair_overwrite]

theorem slice_spectator {n : Nat} (p : WirePair n) (a : WidePauli n)
    (v : WideVec n) (b : Fin n → Bool) :
    slice p (spectatorAction p a v) b =
      phaseVec (spectatorPhase p a b) (slice p v (spectatorBasis p a b)) := by
  simp [slice, spectatorAction, spectatorPhase_setPair,
    spectatorBasis_setPair, phaseVec]

theorem gate_spectator_commutes {n : Nat} (p : WirePair n) (g : Gate)
    (a : WidePauli n) (v : WideVec n) :
    liftPair p (applyGate g) (spectatorAction p a v) =
      spectatorAction p a (liftPair p (applyGate g) v) := by
  funext b
  change pick (applyGate g (slice p (spectatorAction p a v) b)) (b p.c) (b p.t) =
    gphase (spectatorPhase p a b)
      (pick (applyGate g (slice p v (spectatorBasis p a b)))
        (spectatorBasis p a b p.c) (spectatorBasis p a b p.t))
  rw [slice_spectator, gate_phase_commutes, pick_phase,
    spectatorBasis_control, spectatorBasis_target]

theorem spectatorX_step {n : Nat} (p : WirePair n) (g : Gate) (a : WidePauli n) :
    spectatorX p (stepPair g p a) = spectatorX p a := by
  funext i
  by_cases h : i = p.c ∨ i = p.t
  · simp [spectatorX, spectatorMask, h]
  · have hc : i ≠ p.c := fun e => h (Or.inl e)
    have ht : i ≠ p.t := fun e => h (Or.inr e)
    simp [spectatorX, spectatorMask, h, (stepPair_spectator g p a i hc ht).1]

theorem spectatorZ_step {n : Nat} (p : WirePair n) (g : Gate) (a : WidePauli n) :
    spectatorZ p (stepPair g p a) = spectatorZ p a := by
  funext i
  by_cases h : i = p.c ∨ i = p.t
  · simp [spectatorZ, spectatorMask, h]
  · have hc : i ≠ p.c := fun e => h (Or.inl e)
    have ht : i ≠ p.t := fun e => h (Or.inr e)
    simp [spectatorZ, spectatorMask, h, (stepPair_spectator g p a i hc ht).2]

theorem spectatorAction_step {n : Nat} (p : WirePair n) (g : Gate)
    (a : WidePauli n) (v : WideVec n) :
    spectatorAction p (stepPair g p a) v = spectatorAction p a v := by
  unfold spectatorAction spectatorPhase spectatorBasis
  rw [spectatorX_step, spectatorZ_step]

def factorPauli {n : Nat} (p : WirePair n) (a : WidePauli n)
    (v : WideVec n) : WideVec n :=
  liftPair p (applyWord (encode (project p a))) (spectatorAction p a v)

-- Includes nontrivial spectator X/Z factors and their phases, not merely
-- a local Pauli tensored with identity. Relative pair factorization.
theorem factorPauli_intertwine {n : Nat} (p : WirePair n) (g : Gate)
    (a : WidePauli n) (v : WideVec n) :
    liftPair p (applyGate g) (factorPauli p (stepPair g p a) v) =
      factorPauli p a (liftPair p (applyGate g) v) := by
  unfold factorPauli
  rw [stepPair_local, spectatorAction_step, lifted_local_intertwine, gate_spectator_commutes]

#print axioms gate_phase_commutes
#print axioms pick_phase
#print axioms spectatorBasis_control
#print axioms spectatorBasis_target
#print axioms spectatorBasis_setPair
#print axioms spectatorPhase_setPair
#print axioms slice_spectator
#print axioms gate_spectator_commutes
#print axioms spectatorX_step
#print axioms spectatorZ_step
#print axioms spectatorAction_step
#print axioms factorPauli_intertwine

-- Finite fixtures of the factorized action and its gate intertwining.
-- The Python oracle uses a direct global matrix-vector formula, not slices.
def fixtureVector {n : Nat} (seed : Nat) : WideVec n := fun b =>
  let k := packBits b
  ⟨Int.ofNat (k % 7) - 3, Int.ofNat ((k * 3 + seed) % 11) - 5⟩

def exportSpectator (n : Nat) : IO Unit := do
  for i in List.finRange n do
    for j in List.finRange n do
      if h : i ≠ j then
        let p : WirePair n := ⟨i,j,h⟩
        for seed in [0,1,7] do
          let a := decodeMasks n ((seed*17+3)%(2^n)) ((seed*23+5)%(2^n)) (seed%2==1)
          let v : WideVec n := fixtureVector seed
          for g in [Gate.h,.s,.sdg,.x,.z,.cx] do
            let lhs := liftPair p (applyGate g) (factorPauli p (stepPair g p a) v)
            let rhs := factorPauli p a (liftPair p (applyGate g) v)
            for k in List.range (2^n) do
              let b : Fin n → Bool := fun wire => k.testBit wire.val
              let l := lhs b
              let r := rhs b
              IO.println s!"SPECTATOR_ROW,{n},{i.val},{j.val},{seed},{gateName g},{k},{l.re},{l.im},{r.re},{r.im}"

#eval exportSpectator 2
#eval exportSpectator 3
#eval exportSpectator 4

end QContractResearch

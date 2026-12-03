import DiagonalBlock
namespace QContractResearch

-- Tdg is represented by 7 modulo 8. The per-wire residue update
-- matches (old + 1 or old - 1) % 8 in structured_t.py.
def tPower (inverse : Bool) : Nat := if inverse then 7 else 1

def collectResidue : List Bool → Nat → Nat
  | [], k => k % 8
  | g :: gs,k => collectResidue gs ((k + tPower g) % 8)

def phasePower : List Bool → Nat
  | [] => 0
  | g :: gs => tPower g + phasePower gs

theorem collectResidue_sound (gs : List Bool) (k : Nat) :
    collectResidue gs k = (k + phasePower gs) % 8 := by
  induction gs generalizing k with
  | nil => simp [collectResidue,phasePower]
  | cons g gs ih =>
    simp only [collectResidue,phasePower,ih]
    omega

theorem collectResidue_bound (gs : List Bool) (k : Nat) :
    collectResidue gs k < 8 := by
  rw [collectResidue_sound]
  omega

theorem residue_phase_sound (gs : List Bool) (x b : Bool) :
    tDelta (collectResidue gs 0) x b = tDelta (phasePower gs) x b := by
  rw [collectResidue_sound,Nat.zero_add,tDelta_residue]

-- Collect operations on each wire, then reduce only admitted residues.
abbrev TOp (n : Nat) := Fin n × Bool
def residueAt {n : Nat} (ops : List (TOp n)) (i : Fin n) : Nat :=
  collectResidue ((ops.filter (fun op => op.1 == i)).map Prod.snd) 0

def blockEntries {n : Nat} (ops : List (TOp n)) (x b : Fin n → Bool) : List PhaseWire :=
  (List.finRange n).map (fun i => (residueAt ops i,x i,b i))

theorem blockEntries_reducible {n : Nat} (ops : List (TOp n)) (x b : Fin n → Bool)
    (h : ∀ i, x i = false ∨ residueAt ops i % 2 = 0) :
    phaseSum (blockEntries ops x b) = phaseSum ((blockEntries ops x b).map reduceWire) := by
  apply reducible_block_phase
  intro w hw
  simp only [blockEntries,List.mem_map] at hw
  obtain ⟨i,_,rfl⟩ := hw
  exact h i

#print axioms collectResidue_sound
#print axioms collectResidue_bound
#print axioms residue_phase_sound
#print axioms blockEntries_reducible
end QContractResearch

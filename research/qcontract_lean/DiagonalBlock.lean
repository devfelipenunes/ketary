import StructuredPhase
namespace QContractResearch

-- Each entry contributes the phase difference of one distinct wire.
-- This model starts after the contiguous block has been admitted and
-- residues collected. It does not formalize the Python admission loop.
abbrev PhaseWire := Nat × Bool × Bool
def phaseSum : List PhaseWire → Nat
  | [] => 0
  | (k,x,b) :: ws => tDelta k x b + phaseSum ws

def reduceWire (w : PhaseWire) : PhaseWire :=
  (2*((w.1%8)/2),w.2.1,w.2.2)

def reducible (w : PhaseWire) : Prop := w.2.1 = false ∨ w.1%2 = 0

theorem reducible_wire_phase (w : PhaseWire) (h : reducible w) :
    tDelta w.1 w.2.1 w.2.2 =
      tDelta (reduceWire w).1 (reduceWire w).2.1 (reduceWire w).2.2 := by
  rcases w with ⟨k,x,b⟩
  rcases h with hx | hk
  · change x = false at hx
    subst x
    simp [reduceWire,diagonal_no_flip]
  · exact even_T_reduces_S k x b hk

theorem reducible_block_phase (ws : List PhaseWire)
    (h : ∀ w ∈ ws, reducible w) :
    phaseSum ws = phaseSum (ws.map reduceWire) := by
  induction ws with
  | nil => rfl
  | cons w ws ih =>
    have hw := reducible_wire_phase w (h w (by simp))
    have ht := ih (fun j hj => h j (by simp [hj]))
    rcases w with ⟨k,x,b⟩
    simp only [phaseSum,List.map_cons]
    change tDelta k x b + phaseSum ws =
      tDelta (reduceWire (k,x,b)).1 (reduceWire (k,x,b)).2.1 (reduceWire (k,x,b)).2.2 + phaseSum (ws.map reduceWire)
    rw [hw,ht]

-- Even when two odd residues cancel total parity, flipping ONE output
-- bit exposes a mod-4 phase difference. Pauli coordinate phase changes
-- are multiples of four in the eighth-root exponent alphabet.
theorem odd_residue_coordinate_witness (k base : Nat) (h : k%2 = 1) :
    (base + tDelta k true false)%4 ≠ (base + tDelta k true true)%4 := by
  simp [tDelta]
  omega

theorem pauli_relative_phase (base q : Nat) :
    (base + 4*q)%4 = base%4 := by omega

theorem block_odd_wire_exclusion (k base q r : Nat) (h : k%2 = 1) :
    ¬ ((base + tDelta k true false)%4 = (r+4*q)%4 ∧
       (base + tDelta k true true)%4 = r%4) := by
  intro he
  apply odd_residue_coordinate_witness k base h
  rw [he.1,he.2,pauli_relative_phase]

#print axioms reducible_wire_phase
#print axioms reducible_block_phase
#print axioms odd_residue_coordinate_witness
#print axioms pauli_relative_phase
#print axioms block_odd_wire_exclusion
end QContractResearch

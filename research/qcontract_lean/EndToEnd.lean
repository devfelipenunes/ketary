import VerifyCli
import DirectGate
import ScalarRefinement
namespace QContractResearch

-- Composition at the admitted typed boundary. No proof of the Python
-- interpreter, SHA256, JSON library or external caller is implied.
theorem admittedReplay_matrix {n : Nat} (partner : Fin n → Fin n)
    (hp : ∀ i, i ≠ partner i) (ops : List (WideOp n)) (a claimed : Packed)
    (states : List Packed) (budget : Nat)
    (h : checkBoundedReplay ops a claimed states budget true = true) (v : WideVec n) :
    directCircuit ops (globalPauli (unpack claimed) v) =
      globalPauli (unpack a) (directCircuit ops v) := by
  rw [← boundedReplay_pass ops a claimed states budget h]
  rw [directCircuit_eq partner hp,directCircuit_eq partner hp]
  exact wideCircuit_intertwine partner hp ops (unpack a) v

def scalarWalk {n : Nat} : List (WideOp n) → Packed → Packed
  | [],a => a
  | op :: ops,a => scalarWalk ops (scalarStep op a)

theorem scalarWalk_eq {n : Nat} (ops : List (WideOp n)) (a : Packed) :
    scalarWalk ops a = packedWalk ops a := by
  induction ops generalizing a with
  | nil => rfl
  | cons op ops ih => simp only [scalarWalk,packedWalk,ih,scalarStep_eq]

theorem admittedReplay_scalar {n : Nat} (ops : List (WideOp n)) (a claimed : Packed)
    (states : List Packed) (budget : Nat) (verdict : Bool)
    (h : checkBoundedReplay ops a claimed states budget verdict = true) :
    packedEq (scalarWalk ops a) claimed = verdict := by
  have hs := replayVerdict_sound ops a claimed (states.getLastD a) states budget verdict h
  rw [scalarWalk_eq,hs.1,hs.2.1]

#print axioms admittedReplay_matrix
#print axioms scalarWalk_eq
#print axioms admittedReplay_scalar
end QContractResearch

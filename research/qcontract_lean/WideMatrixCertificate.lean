import GlobalPauli
namespace QContractResearch

theorem setPair_sameTarget {n : Nat} (p : WirePair n) (f : Fin n → Bool) (c : Bool) :
    setPair p f c (f p.t) = setBit f p.c c := by
  funext i
  by_cases ht : i = p.t
  · subst i
    simp [setPair, setBit, Ne.symm p.distinct]
  · simp [setPair, setBit, ht]

theorem stepSingle_pair {n : Nat} (g : SingleGate) (p : WirePair n) (a : WidePauli n) :
    stepPair g.localGate p a = stepSingle g p.c a := by
  cases g <;>
    simp [stepPair, replaceLocal, stepSingle, project, SingleGate.localGate,
      propagate, setPair_sameTarget]

-- A supplied distinct spectator for each single-wire gate; this exists
-- for n >= 2. No hidden witness choice or claim about the n=1 edge case.
def wideAction {n : Nat} (partner : Fin n → Fin n)
    (hp : ∀ i, i ≠ partner i) : WideOp n → WideVec n → WideVec n
  | .one g i, v => liftPair ⟨i,partner i,hp i⟩ (applyGate g.localGate) v
  | .cx p, v => liftPair p (applyGate .cx) v

theorem wideAction_intertwine {n : Nat} (partner : Fin n → Fin n)
    (hp : ∀ i, i ≠ partner i) (op : WideOp n) (a : WidePauli n) (v : WideVec n) :
    wideAction partner hp op (globalPauli (wideStep op a) v) =
      globalPauli a (wideAction partner hp op v) := by
  cases op with
  | one g i =>
    change liftPair ⟨i,partner i,hp i⟩ (applyGate g.localGate)
      (globalPauli (stepSingle g i a) v) =
      globalPauli a (liftPair ⟨i,partner i,hp i⟩ (applyGate g.localGate) v)
    rw [← stepSingle_pair g ⟨i,partner i,hp i⟩ a]
    exact global_pair_intertwine ⟨i,partner i,hp i⟩ g.localGate a v
  | cx p => exact global_pair_intertwine p .cx a v

def wideCircuit {n : Nat} (partner : Fin n → Fin n) (hp : ∀ i, i ≠ partner i) :
    List (WideOp n) → WideVec n → WideVec n
  | [], v => v
  | op :: ops, v => wideAction partner hp op (wideCircuit partner hp ops v)

theorem wideCircuit_intertwine {n : Nat} (partner : Fin n → Fin n)
    (hp : ∀ i, i ≠ partner i) (steps : List (WideOp n))
    (a : WidePauli n) (v : WideVec n) :
    wideCircuit partner hp steps (globalPauli (wideWalk steps a) v) =
      globalPauli a (wideCircuit partner hp steps v) := by
  induction steps generalizing a with
  | nil => rfl
  | cons op ops ih =>
    simp only [wideCircuit, wideWalk]
    rw [ih (wideStep op a), wideAction_intertwine]

theorem wideCertificate_matrix_sound {n : Nat} (partner : Fin n → Fin n)
    (hp : ∀ i, i ≠ partner i) (steps : List (WideOp n))
    (a goal : WidePauli n) (states : List (WidePauli n)) (budget : Nat)
    (h : checkWideCertificate steps a goal states budget = true) (v : WideVec n) :
    wideCircuit partner hp steps (globalPauli goal v) =
      globalPauli a (wideCircuit partner hp steps v) := by
  rw [← (wideCertificate_sound steps a goal states budget h).1]
  exact wideCircuit_intertwine partner hp steps a v

#print axioms setPair_sameTarget
#print axioms stepSingle_pair
#print axioms wideAction_intertwine
#print axioms wideCircuit_intertwine
#print axioms wideCertificate_matrix_sound
end QContractResearch

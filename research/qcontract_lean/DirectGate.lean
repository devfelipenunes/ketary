import WideMatrixCertificate
namespace QContractResearch

-- A one-wire action defined without selecting a spectator.
def oneAction {n : Nat} (g : SingleGate) (i : Fin n) (v : WideVec n) : WideVec n :=
  fun b =>
    let lo := v (setBit b i false)
    let hi := v (setBit b i true)
    match g with
    | .h => if b i then gsub lo hi else gadd lo hi
    | .s => if b i then gi hi else lo
    | .sdg => if b i then gneg (gi hi) else lo
    | .x => if b i then lo else hi
    | .z => if b i then gneg hi else lo

theorem setBit_same {n : Nat} (b : Fin n → Bool) (i : Fin n) :
    setBit b i (b i) = b := by
  funext j
  by_cases h : j = i
  · subst j; simp [setBit]
  · simp [setBit,h]

theorem oneAction_pair {n : Nat} (g : SingleGate) (p : WirePair n) (v : WideVec n) :
    liftPair p (applyGate g.localGate) v = oneAction g p.c v := by
  funext b
  have h0 := setPair_sameTarget p b false
  have h1 := setPair_sameTarget p b true
  cases ht : b p.t <;> cases hc : b p.c <;> cases g <;>
    simp [liftPair, slice, pick, oneAction, SingleGate.localGate, applyGate, ht, hc,
      ← ht] at h0 h1 ⊢ <;> rw [h0,h1] <;> rfl

theorem oneAction_partner_independent {n : Nat} (g : SingleGate)
    (p q : WirePair n) (h : p.c = q.c) (v : WideVec n) :
    liftPair p (applyGate g.localGate) v = liftPair q (applyGate g.localGate) v := by
  rw [oneAction_pair,oneAction_pair,h]

def directAction {n : Nat} : WideOp n → WideVec n → WideVec n
  | .one g i, v => oneAction g i v
  | .cx p, v => liftPair p (applyGate .cx) v

theorem directAction_eq {n : Nat} (partner : Fin n → Fin n)
    (hp : ∀ i, i ≠ partner i) (op : WideOp n) (v : WideVec n) :
    directAction op v = wideAction partner hp op v := by
  cases op with
  | one g i => exact (oneAction_pair g ⟨i,partner i,hp i⟩ v).symm
  | cx p => rfl

def directCircuit {n : Nat} : List (WideOp n) → WideVec n → WideVec n
  | [], v => v
  | op :: ops,v => directAction op (directCircuit ops v)

theorem directCircuit_eq {n : Nat} (partner : Fin n → Fin n)
    (hp : ∀ i, i ≠ partner i) (ops : List (WideOp n)) (v : WideVec n) :
    directCircuit ops v = wideCircuit partner hp ops v := by
  induction ops with
  | nil => rfl
  | cons op ops ih => simp only [directCircuit,wideCircuit,ih,directAction_eq partner hp]

theorem directCertificate_sound {n : Nat} (partner : Fin n → Fin n)
    (hp : ∀ i, i ≠ partner i) (steps : List (WideOp n))
    (a goal : WidePauli n) (states : List (WidePauli n)) (budget : Nat)
    (h : checkWideCertificate steps a goal states budget = true) (v : WideVec n) :
    directCircuit steps (globalPauli goal v) =
      globalPauli a (directCircuit steps v) := by
  rw [directCircuit_eq partner hp,directCircuit_eq partner hp]
  exact wideCertificate_matrix_sound partner hp steps a goal states budget h v

#print axioms setBit_same
#print axioms oneAction_pair
#print axioms oneAction_partner_independent
#print axioms directAction_eq
#print axioms directCircuit_eq
#print axioms directCertificate_sound
end QContractResearch

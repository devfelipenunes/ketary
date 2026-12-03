import EndToEnd
namespace QContractResearch

theorem finOne_unique (i : Fin 1) : i = 0 := by
  apply Fin.ext
  have h := i.isLt
  omega

theorem finOne_function {α : Type} (f : Fin 1 → α) :
    f = fun _ => f 0 := by
  funext i
  rw [finOne_unique i]

theorem finOne_setBit (f : Fin 1 → Bool) (i : Fin 1) (b : Bool) :
    setBit f i b = fun _ => b := by
  funext j
  have h : j = i := (finOne_unique j).trans (finOne_unique i).symm
  simp [setBit,h]

def singletonPauli (x z s : Bool) : WidePauli 1 :=
  ⟨fun _ => x,fun _ => z,s⟩

theorem singletonPauli_repr (a : WidePauli 1) :
    a = singletonPauli (a.x 0) (a.z 0) a.negative := by
  cases a with
  | mk x z s =>
    change WidePauli.mk x z s = WidePauli.mk (fun _ => x 0) (fun _ => z 0) s
    congr 1
    · exact finOne_function x
    · exact finOne_function z

theorem globalPauli_one_eval (x z s b : Bool) (v : WideVec 1) :
    globalPauli (singletonPauli x z s) v (fun _ => b) =
      gphase (2*bit s + wireExponent x z b) (v (fun _ => Bool.xor b x)) := by
  rw [globalPauli,exponentSum_terms]
  simp [singletonPauli,globalBasis,List.finRange_succ,sumTerms]

theorem stepSingle_one_eval (g : SingleGate) (i : Fin 1) (x z s : Bool) :
    stepSingle g i (singletonPauli x z s) =
      singletonPauli (propagate g.localGate ⟨x,false,z,false,s⟩).xc
        (propagate g.localGate ⟨x,false,z,false,s⟩).zc
        (propagate g.localGate ⟨x,false,z,false,s⟩).negative := by
  simp [stepSingle,singletonPauli,finOne_setBit]

set_option maxHeartbeats 10000000 in
theorem singleWire_intertwine (g : SingleGate) (i : Fin 1)
    (a : WidePauli 1) (v : WideVec 1) :
    oneAction g i (globalPauli (stepSingle g i a) v) =
      globalPauli a (oneAction g i v) := by
  rw [singletonPauli_repr a,stepSingle_one_eval]
  funext b
  rw [finOne_function b]
  generalize a.x 0 = x
  generalize a.z 0 = z
  generalize a.negative = s
  generalize b 0 = bb
  cases g <;> cases x <;> cases z <;> cases s <;> cases bb <;>
    simp [oneAction,finOne_setBit,globalPauli_one_eval,SingleGate.localGate,propagate,
      wireExponent,bit,gphase,gadd,gsub,gneg,gi] <;>
    cases v (fun _ => false) <;> cases v (fun _ => true) <;>
    simp [gadd,gsub,gneg,gi] <;> omega

theorem directStep_one_intertwine (op : WideOp 1) (a : WidePauli 1) (v : WideVec 1) :
    directAction op (globalPauli (wideStep op a) v) =
      globalPauli a (directAction op v) := by
  cases op with
  | one g i => exact singleWire_intertwine g i a v
  | cx p => exact False.elim (p.distinct ((finOne_unique p.c).trans (finOne_unique p.t).symm))

theorem directCircuit_one_intertwine (ops : List (WideOp 1)) (a : WidePauli 1) (v : WideVec 1) :
    directCircuit ops (globalPauli (wideWalk ops a) v) =
      globalPauli a (directCircuit ops v) := by
  induction ops generalizing a with
  | nil => rfl
  | cons op ops ih =>
    simp only [directCircuit,wideWalk]
    rw [ih (wideStep op a),directStep_one_intertwine]

theorem admittedReplay_one_matrix (ops : List (WideOp 1)) (a claimed : Packed)
    (states : List Packed) (budget : Nat)
    (h : checkBoundedReplay ops a claimed states budget true = true) (v : WideVec 1) :
    directCircuit ops (globalPauli (unpack claimed) v) =
      globalPauli (unpack a) (directCircuit ops v) := by
  rw [← boundedReplay_pass ops a claimed states budget h]
  exact directCircuit_one_intertwine ops (unpack a) v

#print axioms finOne_unique
#print axioms finOne_function
#print axioms finOne_setBit
#print axioms singletonPauli_repr
#print axioms globalPauli_one_eval
#print axioms stepSingle_one_eval
#print axioms singleWire_intertwine
#print axioms directStep_one_intertwine
#print axioms directCircuit_one_intertwine
#print axioms admittedReplay_one_matrix
end QContractResearch

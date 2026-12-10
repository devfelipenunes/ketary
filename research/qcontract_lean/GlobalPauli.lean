import SpectatorSemantics
import WideCertificate

namespace QContractResearch

-- Pair-independent signed Pauli action on every Gaussian-integer coordinate.
def wireExponent (x z b : Bool) : Nat :=
  bit (x && z) + 2 * bit (z && Bool.xor b x)

def globalBasis {n : Nat} (a : WidePauli n) (b : Fin n → Bool) : Fin n → Bool :=
  fun i => Bool.xor (b i) (a.x i)

def globalPauli {n : Nat} (a : WidePauli n) (v : WideVec n) : WideVec n :=
  fun b => gphase (2 * bit a.negative + exponentSum a.x a.z b) (v (globalBasis a b))

theorem phase_add (k l : Nat) (v : GI) :
    gphase k (gphase l v) = gphase (k+l) v := by
  have hk : k % 4 = 0 ∨ k % 4 = 1 ∨ k % 4 = 2 ∨ k % 4 = 3 := by omega
  have hl : l % 4 = 0 ∨ l % 4 = 1 ∨ l % 4 = 2 ∨ l % 4 = 3 := by omega
  rcases hk with hk | hk | hk | hk <;> rcases hl with hl | hl | hl | hl <;>
    cases v <;> simp [gphase, Nat.add_mod k l 4, hk, hl, gi, gneg]

-- List arithmetic makes explicit why each wire contributes exactly once.
def sumTerms {α : Type} (f : α → Nat) : List α → Nat
  | [] => 0
  | i :: is => f i + sumTerms f is

theorem sumTerms_add {α : Type} (f g : α → Nat) (xs : List α) :
    sumTerms (fun i => f i + g i) xs = sumTerms f xs + sumTerms g xs := by
  induction xs with
  | nil => rfl
  | cons i is ih => simp [sumTerms, ih]; omega

theorem sumTerms_delta {α : Type} [DecidableEq α] (xs : List α)
    (i : α) (k : Nat) (h : xs.Nodup) :
    sumTerms (fun j => if j = i then k else 0) xs = if i ∈ xs then k else 0 := by
  induction xs with
  | nil => simp [sumTerms]
  | cons j js ih =>
    have hn : j ∉ js ∧ js.Nodup := by simpa using h
    by_cases he : j = i
    · subst j
      simp [sumTerms, ih hn.2, hn.1]
    · have he' : i ≠ j := Ne.symm he
      simp [sumTerms, ih hn.2, he, he']

theorem fold_exponents {α : Type} (f : α → Nat) (xs : List α) (acc : Nat) :
    xs.foldl (fun a i => a + f i) acc = acc + sumTerms f xs := by
  induction xs generalizing acc with
  | nil => simp [sumTerms]
  | cons i is ih => simp [List.foldl, sumTerms, ih]; omega

theorem exponentSum_terms {n : Nat} (x z b : Fin n → Bool) :
    exponentSum x z b = sumTerms (fun i => wireExponent (x i) (z i) (b i)) (List.finRange n) := by
  unfold exponentSum
  have he : (fun acc i => acc + bit (x i && z i) + 2 * bit (z i && Bool.xor (b i) (x i))) =
      (fun acc i => acc + wireExponent (x i) (z i) (b i)) := by
    funext acc i
    unfold wireExponent
    omega
  rw [he, fold_exponents, Nat.zero_add]

-- Lean 4.32.2 predates List.nodup_finRange in core.
theorem finRange_noDuplicates (n : Nat) : (List.finRange n).Nodup := by
  induction n with
  | zero => simp
  | succ n ih =>
    rw [List.finRange_succ, List.nodup_cons]
    constructor
    · simp
      intro x hx
      have hv := congrArg Fin.val hx
      change x.val + 1 = 0 at hv
      omega
    · change ((List.finRange n).map Fin.succ).Pairwise (· ≠ ·)
      apply List.Pairwise.map Fin.succ _ ih
      intro a b hab he
      apply hab
      exact Fin.ext (by
        have hv := congrArg Fin.val he
        simp at hv
        exact hv)

theorem exponent_partition {n : Nat} (p : WirePair n) (a : WidePauli n)
    (b : Fin n → Bool) :
    exponentSum a.x a.z b =
      spectatorPhase p a b + wireExponent (a.x p.c) (a.z p.c) (b p.c) +
        wireExponent (a.x p.t) (a.z p.t) (b p.t) := by
  let f := fun i => wireExponent (spectatorX p a i) (spectatorZ p a i) (setPair p b false false i)
  let c := fun i => if i = p.c then wireExponent (a.x p.c) (a.z p.c) (b p.c) else 0
  let t := fun i => if i = p.t then wireExponent (a.x p.t) (a.z p.t) (b p.t) else 0
  have hp : (fun i => wireExponent (a.x i) (a.z i) (b i)) =
      (fun i => (f i + c i) + t i) := by
    funext i
    by_cases hc : i = p.c
    · subst i
      simp [f, c, t, spectatorX, spectatorZ, spectatorMask, wireExponent, bit, p.distinct]
    · by_cases ht : i = p.t
      · subst i
        simp [f, c, t, spectatorX, spectatorZ, spectatorMask, wireExponent, bit, Ne.symm p.distinct]
      · simp [f, c, t, spectatorX, spectatorZ, spectatorMask, hc, ht, setPair_spectator]
  unfold spectatorPhase
  rw [exponentSum_terms, exponentSum_terms, hp, sumTerms_add, sumTerms_add]
  change sumTerms f (List.finRange n) + sumTerms c (List.finRange n) +
      sumTerms t (List.finRange n) = _
  unfold c t
  rw [sumTerms_delta _ _ _ (finRange_noDuplicates n), sumTerms_delta _ _ _ (finRange_noDuplicates n)]
  simp [f]

theorem globalBasis_partition {n : Nat} (p : WirePair n) (a : WidePauli n)
    (b : Fin n → Bool) :
    globalBasis a b = setPair p (spectatorBasis p a b)
      (Bool.xor (b p.c) (a.x p.c)) (Bool.xor (b p.t) (a.x p.t)) := by
  funext i
  by_cases hc : i = p.c
  · subst i; simp [globalBasis, setPair_control]
  · by_cases ht : i = p.t
    · subst i; simp [globalBasis, setPair_target]
    · simp [globalBasis, spectatorBasis, spectatorX, spectatorMask, setPair_spectator, hc, ht]

theorem pick_slice {n : Nat} (p : WirePair n) (v : WideVec n)
    (b : Fin n → Bool) (c t : Bool) :
    pick (slice p v b) c t = v (setPair p b c t) := by
  cases c <;> cases t <;> rfl

set_option maxHeartbeats 30000000 in
theorem pick_word_action (a : Signed) (v : Vec4) (c t : Bool) :
    pick (applyWord (encode a) v) c t =
      gphase (2 * bit a.negative + wireExponent a.xc a.zc c + wireExponent a.xt a.zt t)
        (pick v (Bool.xor c a.xc) (Bool.xor t a.xt)) := by
  cases a with
  | mk xc xt zc zt negative =>
    cases xc <;> cases xt <;> cases zc <;> cases zt <;> cases negative <;>
      cases c <;> cases t <;> cases v <;>
      simp [pick, applyWord, encode, bit, wireExponent, signIf, gphase, gi, gneg]

theorem factorPauli_global {n : Nat} (p : WirePair n) (a : WidePauli n)
    (v : WideVec n) : factorPauli p a v = globalPauli a v := by
  funext b
  unfold factorPauli liftPair globalPauli
  rw [pick_word_action, pick_slice]
  unfold spectatorAction
  rw [spectatorPhase_setPair, spectatorBasis_setPair, phase_add]
  rw [globalBasis_partition p a b, exponent_partition p a b]
  simp only [project]
  congr 1 <;> omega

theorem global_pair_intertwine {n : Nat} (p : WirePair n) (g : Gate)
    (a : WidePauli n) (v : WideVec n) :
    liftPair p (applyGate g) (globalPauli (stepPair g p a) v) =
      globalPauli a (liftPair p (applyGate g) v) := by
  rw [← factorPauli_global p (stepPair g p a) v,
      ← factorPauli_global p a (liftPair p (applyGate g) v)]
  exact factorPauli_intertwine p g a v

-- A proof of pair independence follows, without any assumption on width.
theorem factorPauli_pair_independent {n : Nat} (p q : WirePair n)
    (a : WidePauli n) (v : WideVec n) :
    factorPauli p a v = factorPauli q a v := by
  rw [factorPauli_global, factorPauli_global]

-- Mixed-position circuits of paired local gates. Single-wire gates
-- can be represented on any distinct dummy spectator; the relation
-- to stepSingle and the one-wire edge case are checked separately.
abbrev PairedOp (n : Nat) := Gate × WirePair n
def pairedWalk {n : Nat} : List (PairedOp n) → WidePauli n → WidePauli n
  | [], a => a
  | (g,p) :: gs, a => pairedWalk gs (stepPair g p a)

def pairedCircuit {n : Nat} : List (PairedOp n) → WideVec n → WideVec n
  | [], v => v
  | (g,p) :: gs, v => liftPair p (applyGate g) (pairedCircuit gs v)

theorem paired_circuit_intertwine {n : Nat} (steps : List (PairedOp n))
    (a : WidePauli n) (v : WideVec n) :
    pairedCircuit steps (globalPauli (pairedWalk steps a) v) =
      globalPauli a (pairedCircuit steps v) := by
  induction steps generalizing a with
  | nil => rfl
  | cons op ops ih =>
    rcases op with ⟨g,p⟩
    simp only [pairedWalk, pairedCircuit]
    rw [ih (stepPair g p a), global_pair_intertwine]

#print axioms phase_add
#print axioms sumTerms_add
#print axioms sumTerms_delta
#print axioms fold_exponents
#print axioms exponentSum_terms
#print axioms finRange_noDuplicates
#print axioms exponent_partition
#print axioms globalBasis_partition
#print axioms pick_slice
#print axioms pick_word_action
#print axioms factorPauli_global
#print axioms global_pair_intertwine
#print axioms factorPauli_pair_independent
#print axioms paired_circuit_intertwine

-- Export the canonical action and all pair factorizations, on each basis
-- coordinate. Separate mixed-pair circuit examples compare full actions.
def exportGlobal (n : Nat) (h : 1 < n) : IO Unit := do
  let first : Fin n := ⟨0,by omega⟩
  let last : Fin n := ⟨n-1,by omega⟩
  let mid : Fin n := ⟨n/2,by omega⟩
  let hd : first ≠ last := by
    intro e
    have he := congrArg Fin.val e
    dsimp [first,last] at he
    omega
  let p : WirePair n := ⟨first,last,hd⟩
  let q : WirePair n := ⟨last,first,Ne.symm hd⟩
  let gs : List (PairedOp n) :=
    [(.h,p),(.cx,q),(.s,q),(.cx,p)] ++
    (if hm : first ≠ mid then [(.cx,⟨first,mid,hm⟩)] else []) ++ [(.sdg,p),(.x,q),(.z,p)]
  for seed in [0,1,7] do
    let a := decodeMasks n ((seed*17+3)%(2^n)) ((seed*23+5)%(2^n)) (seed%2==1)
    let v : WideVec n := fixtureVector seed
    let goal := pairedWalk gs a
    let lhs := pairedCircuit gs (globalPauli goal v)
    let rhs := globalPauli a (pairedCircuit gs v)
    for k in List.range (2^n) do
      let b : Fin n → Bool := fun wire => k.testBit wire.val
      let l := lhs b
      let r := rhs b
      IO.println s!"GLOBAL_CIRCUIT,{n},{seed},{k},{maskRow goal},{l.re},{l.im},{r.re},{r.im}"
    for i in List.finRange n do
      for j in List.finRange n do
        if hij : i ≠ j then
          let pair : WirePair n := ⟨i,j,hij⟩
          for k in List.range (2^n) do
            let b : Fin n → Bool := fun wire => k.testBit wire.val
            let l := factorPauli pair a v b
            let r := globalPauli a v b
            IO.println s!"GLOBAL_FACTOR,{n},{i.val},{j.val},{seed},{k},{l.re},{l.im},{r.re},{r.im}"

#eval exportGlobal 2 (by decide)
#eval exportGlobal 3 (by decide)
#eval exportGlobal 4 (by decide)

end QContractResearch

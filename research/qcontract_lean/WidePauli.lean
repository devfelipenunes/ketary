import CircuitSemantics

namespace QContractResearch

-- Width-safe bit positions; all finite widths, not a dense allocation.
structure WidePauli (n : Nat) where
  x : Fin n → Bool
  z : Fin n → Bool
  negative : Bool

structure WirePair (n : Nat) where
  c : Fin n
  t : Fin n
  distinct : c ≠ t

def setBit {n : Nat} (f : Fin n → Bool) (i : Fin n) (b : Bool) : Fin n → Bool :=
  fun j => if j = i then b else f j

def setPair {n : Nat} (p : WirePair n) (f : Fin n → Bool) (c t : Bool) : Fin n → Bool :=
  setBit (setBit f p.c c) p.t t

theorem setPair_control {n : Nat} (p : WirePair n) (f : Fin n → Bool) (c t : Bool) :
    setPair p f c t p.c = c := by
  simp [setPair, setBit, p.distinct]

theorem setPair_target {n : Nat} (p : WirePair n) (f : Fin n → Bool) (c t : Bool) :
    setPair p f c t p.t = t := by
  simp [setPair, setBit]

theorem setPair_spectator {n : Nat} (p : WirePair n) (f : Fin n → Bool)
    (c t : Bool) (i : Fin n) (hc : i ≠ p.c) (ht : i ≠ p.t) :
    setPair p f c t i = f i := by
  simp [setPair, setBit, hc, ht]

theorem setPair_overwrite {n : Nat} (p : WirePair n) (f : Fin n → Bool)
    (c t c' t' : Bool) :
    setPair p (setPair p f c t) c' t' = setPair p f c' t' := by
  funext i
  by_cases ht : i = p.t
  · simp [setPair, setBit, ht]
  · by_cases hc : i = p.c
    · simp [setPair, setBit, hc, ht]
    · simp [setPair, setBit, hc, ht]

def project {n : Nat} (p : WirePair n) (a : WidePauli n) : Signed :=
  ⟨a.x p.c, a.x p.t, a.z p.c, a.z p.t, a.negative⟩

def replaceLocal {n : Nat} (p : WirePair n) (a : WidePauli n) (b : Signed) : WidePauli n :=
  ⟨setPair p a.x b.xc b.xt, setPair p a.z b.zc b.zt, b.negative⟩

theorem project_replace {n : Nat} (p : WirePair n) (a : WidePauli n) (b : Signed) :
    project p (replaceLocal p a b) = b := by
  cases b
  simp [project, replaceLocal, setPair_control, setPair_target]

def stepPair {n : Nat} (g : Gate) (p : WirePair n) (a : WidePauli n) : WidePauli n :=
  replaceLocal p a (propagate g (project p a))

theorem stepPair_local {n : Nat} (g : Gate) (p : WirePair n) (a : WidePauli n) :
    project p (stepPair g p a) = propagate g (project p a) := by
  exact project_replace p a (propagate g (project p a))

theorem stepPair_spectator {n : Nat} (g : Gate) (p : WirePair n) (a : WidePauli n)
    (i : Fin n) (hc : i ≠ p.c) (ht : i ≠ p.t) :
    (stepPair g p a).x i = a.x i ∧ (stepPair g p a).z i = a.z i := by
  simp [stepPair, replaceLocal, setPair_spectator, hc, ht]

-- Single gates at any width including one qubit. No dummy wire required.
inductive SingleGate where
  | h | s | sdg | x | z
  deriving DecidableEq, Repr

def SingleGate.localGate : SingleGate → Gate
  | .h => .h | .s => .s | .sdg => .sdg | .x => .x | .z => .z

def stepSingle {n : Nat} (g : SingleGate) (i : Fin n) (a : WidePauli n) : WidePauli n :=
  let b := propagate g.localGate ⟨a.x i,false,a.z i,false,a.negative⟩
  ⟨setBit a.x i b.xc, setBit a.z i b.zc, b.negative⟩

theorem stepSingle_spectator {n : Nat} (g : SingleGate) (i j : Fin n)
    (a : WidePauli n) (h : j ≠ i) :
    (stepSingle g i a).x j = a.x j ∧ (stepSingle g i a).z j = a.z j := by
  simp [stepSingle, setBit, h]

inductive WideOp (n : Nat) where
  | one (g : SingleGate) (wire : Fin n)
  | cx (wires : WirePair n)

def wideStep {n : Nat} : WideOp n → WidePauli n → WidePauli n
  | .one g i, a => stepSingle g i a
  | .cx p, a => stepPair .cx p a

def wideWalk {n : Nat} : List (WideOp n) → WidePauli n → WidePauli n
  | [], a => a
  | g :: gs, a => wideWalk gs (wideStep g a)

theorem wideWalk_append {n : Nat} (xs ys : List (WideOp n)) (a : WidePauli n) :
    wideWalk (xs ++ ys) a = wideWalk ys (wideWalk xs a) := by
  induction xs generalizing a with
  | nil => rfl
  | cons g gs ih => simp [wideWalk, ih]

-- Natural-number mask decoding matches the SDK's little-endian convention.
-- This is a bit-level model, not a proof of Python's packed XOR updates.
def decodeMasks (n x z : Nat) (neg : Bool) : WidePauli n :=
  ⟨fun i => x.testBit i.val, fun i => z.testBit i.val, neg⟩

theorem decode_project {n : Nat} (p : WirePair n) (x z : Nat) (neg : Bool) :
    project p (decodeMasks n x z neg) =
      ⟨x.testBit p.c.val,x.testBit p.t.val,z.testBit p.c.val,z.testBit p.t.val,neg⟩ := rfl

-- Lift a local vector operator into the fibers at arbitrary distinct wires.
-- The ambient vector can have arbitrary Gaussian coordinates.
abbrev WideVec (n : Nat) := (Fin n → Bool) → GI

def slice {n : Nat} (p : WirePair n) (v : WideVec n) (b : Fin n → Bool) : Vec4 :=
  ⟨v (setPair p b false false), v (setPair p b true false),
   v (setPair p b false true), v (setPair p b true true)⟩

def pick (v : Vec4) (c t : Bool) : GI :=
  if t then (if c then v.v11 else v.v10) else (if c then v.v01 else v.v00)

def liftPair {n : Nat} (p : WirePair n) (op : Vec4 → Vec4) (v : WideVec n) : WideVec n :=
  fun b => pick (op (slice p v b)) (b p.c) (b p.t)

theorem slice_invariant {n : Nat} (p : WirePair n) (v : WideVec n)
    (b : Fin n → Bool) (c t : Bool) :
    slice p v (setPair p b c t) = slice p v b := by
  simp [slice, setPair_overwrite]

theorem slice_lift {n : Nat} (p : WirePair n) (op : Vec4 → Vec4)
    (v : WideVec n) (b : Fin n → Bool) :
    slice p (liftPair p op v) b = op (slice p v b) := by
  simp [slice, liftPair, slice_invariant, setPair_overwrite, setPair_control, setPair_target, pick] <;>
    cases op (slice p v b) <;> rfl

-- Actual matrix-action lifting theorem for any pair of distinct positions.
-- Only the local Pauli factor is lifted here; spectator Pauli tensor factors,
-- complex normalization, and arbitrary mixed-pair circuits remain open.
theorem lifted_local_intertwine {n : Nat} (p : WirePair n) (g : Gate)
    (a : Signed) (v : WideVec n) :
    liftPair p (applyGate g) (liftPair p (applyWord (encode (propagate g a))) v) =
      liftPair p (applyWord (encode a)) (liftPair p (applyGate g) v) := by
  funext b
  change pick (applyGate g (slice p (liftPair p (applyWord (encode (propagate g a))) v) b)) (b p.c) (b p.t) =
    pick (applyWord (encode a) (slice p (liftPair p (applyGate g) v) b)) (b p.c) (b p.t)
  rw [slice_lift, slice_lift, local_vector_intertwine]

#print axioms setPair_control
#print axioms setPair_target
#print axioms setPair_spectator
#print axioms setPair_overwrite
#print axioms project_replace
#print axioms stepPair_local
#print axioms stepPair_spectator
#print axioms stepSingle_spectator
#print axioms wideWalk_append
#print axioms decode_project
#print axioms slice_invariant
#print axioms slice_lift
#print axioms lifted_local_intertwine

-- Export deterministic width/position fixtures for independent installed-wheel checks.
def packBits {n : Nat} (f : Fin n → Bool) : Nat :=
  (List.finRange n).foldl (fun acc i => acc + (if f i then 2^i.val else 0)) 0

def maskRow {n : Nat} (p : WidePauli n) : String :=
  s!"{packBits p.x},{packBits p.z},{bit p.negative}"

def exportWide (n : Nat) : IO Unit := do
  for i in List.finRange n do
    for seed in [0,1,2,3,5,7,11,19] do
      let m := 2^n
      let x := (seed * 17 + 3) % m
      let z := (seed * 23 + 5) % m
      let neg := seed % 2 == 1
      let a := decodeMasks n x z neg
      for g in [SingleGate.h,.s,.sdg,.x,.z] do
        IO.println s!"WIDE_ROW,{n},{gateName g.localGate},{i.val},-1,{maskRow a},{maskRow (stepSingle g i a)}"
      for j in List.finRange n do
        if h : i ≠ j then
          IO.println s!"WIDE_ROW,{n},cx,{i.val},{j.val},{maskRow a},{maskRow (stepPair .cx ⟨i,j,h⟩ a)}"

#eval exportWide 1
#eval exportWide 2
#eval exportWide 3
#eval exportWide 5
#eval exportWide 8

end QContractResearch

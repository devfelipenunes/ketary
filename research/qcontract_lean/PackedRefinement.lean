import MaskBoundary
namespace QContractResearch

-- A mathematical natural-number implementation of the exact scalar
-- mask formulas. Prove pointwise correspondence, not Python execution.
def flipMask (x i : Nat) (b : Bool) : Nat := toggleMask x i b

theorem flipMask_decode {n : Nat} (x : Nat) (i : Fin n) (b : Bool) :
    (fun j : Fin n => (flipMask x i.val b).testBit j.val) =
      setBit (fun j : Fin n => x.testBit j.val) i (Bool.xor (x.testBit i.val) b) := by
  funext j
  by_cases h : j = i
  · subst j; simp [flipMask,setBit,toggleMask_at]
  · have hv : i.val ≠ j.val := fun e => h (Fin.ext e.symm)
    simp [flipMask,setBit,h,toggleMask_other _ _ _ _ hv]

def writeMask (x i : Nat) (b : Bool) : Nat :=
  toggleMask x i (Bool.xor (x.testBit i) b)

theorem writeMask_decode {n : Nat} (x : Nat) (i : Fin n) (b : Bool) :
    (fun j : Fin n => (writeMask x i.val b).testBit j.val) =
      setBit (fun j : Fin n => x.testBit j.val) i b := by
  have hh := flipMask_decode x i (Bool.xor (x.testBit i.val) b)
  change (fun j : Fin n => (writeMask x i.val b).testBit j.val) = _ at hh
  have he : Bool.xor (x.testBit i.val) (Bool.xor (x.testBit i.val) b) = b := by
    cases x.testBit i.val <;> cases b <;> rfl
  rw [he] at hh
  exact hh

def writePairMask {n : Nat} (x : Nat) (p : WirePair n) (c t : Bool) : Nat :=
  writeMask (writeMask x p.c.val c) p.t.val t

theorem writePairMask_decode {n : Nat} (x : Nat) (p : WirePair n) (c t : Bool) :
    (fun j : Fin n => (writePairMask x p c t).testBit j.val) =
      setPair p (fun j : Fin n => x.testBit j.val) c t := by
  unfold writePairMask setPair
  rw [writeMask_decode,writeMask_decode]

structure Packed where
  x : Nat
  z : Nat
  negative : Bool

def unpack {n : Nat} (a : Packed) : WidePauli n := decodeMasks n a.x a.z a.negative

def packedStep {n : Nat} (op : WideOp n) (a : Packed) : Packed :=
  match op with
  | .one g i =>
    let b := propagate g.localGate ⟨a.x.testBit i.val,false,a.z.testBit i.val,false,a.negative⟩
    ⟨writeMask a.x i.val b.xc,writeMask a.z i.val b.zc,b.negative⟩
  | .cx p =>
    let b := propagate .cx ⟨a.x.testBit p.c.val,a.x.testBit p.t.val,
      a.z.testBit p.c.val,a.z.testBit p.t.val,a.negative⟩
    ⟨writePairMask a.x p b.xc b.xt,writePairMask a.z p b.zc b.zt,b.negative⟩

theorem packedStep_refines {n : Nat} (op : WideOp n) (a : Packed) :
    unpack (packedStep op a) = wideStep op (unpack a) := by
  cases op with
  | one g i =>
    simp only [packedStep,unpack,wideStep,stepSingle,decodeMasks]
    rw [writeMask_decode,writeMask_decode]
  | cx p =>
    simp only [packedStep,unpack,wideStep,stepPair,replaceLocal,project,decodeMasks]
    rw [writePairMask_decode,writePairMask_decode]

def packedWalk {n : Nat} : List (WideOp n) → Packed → Packed
  | [],a => a
  | op :: ops,a => packedWalk ops (packedStep op a)

theorem packedWalk_refines {n : Nat} (ops : List (WideOp n)) (a : Packed) :
    unpack (packedWalk ops a) = wideWalk ops (unpack a) := by
  induction ops generalizing a with
  | nil => rfl
  | cons op ops ih =>
    simp only [packedWalk,wideWalk]
    rw [ih,packedStep_refines]

#print axioms flipMask_decode
#print axioms writeMask_decode
#print axioms writePairMask_decode
#print axioms packedStep_refines
#print axioms packedWalk_refines
end QContractResearch

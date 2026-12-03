import PackedRefinement
namespace QContractResearch

-- Direct translation of the admitted scalar step in wide_clifford.py.
-- Python bool/int conversion and program admission are outside this
-- mathematical model; every wire is a Fin n and CX wires are distinct.
def scalarStep {n : Nat} (op : WideOp n) (a : Packed) : Packed :=
  match op with
  | .one g i =>
    let x := a.x.testBit i.val
    let z := a.z.testBit i.val
    match g with
    | .h => ⟨flipMask a.x i.val (Bool.xor x z),flipMask a.z i.val (Bool.xor x z),
        Bool.xor a.negative (x && z)⟩
    | .s => ⟨a.x,flipMask a.z i.val x,Bool.xor a.negative (x && !z)⟩
    | .sdg => ⟨a.x,flipMask a.z i.val x,Bool.xor a.negative (x && z)⟩
    | .x => ⟨a.x,a.z,Bool.xor a.negative z⟩
    | .z => ⟨a.x,a.z,Bool.xor a.negative x⟩
  | .cx p =>
    let x := a.x.testBit p.c.val
    let z := a.z.testBit p.c.val
    let u := a.x.testBit p.t.val
    let v := a.z.testBit p.t.val
    ⟨flipMask a.x p.t.val x,flipMask a.z p.c.val v,
      Bool.xor a.negative (x && v && !(Bool.xor u z))⟩

theorem xor_cancel_target (x y : Bool) : Bool.xor x (Bool.xor x y) = y := by
  cases x <;> cases y <;> rfl

theorem writeMask_keep (x i : Nat) : writeMask x i (x.testBit i) = x := by
  have h : Bool.xor (x.testBit i) (x.testBit i) = false := by cases x.testBit i <;> rfl
  simp [writeMask,h,toggleMask]

theorem writeMask_flip (x i : Nat) (b : Bool) :
    writeMask x i (Bool.xor (x.testBit i) b) = flipMask x i b := by
  simp [writeMask,flipMask,xor_cancel_target]

theorem writeMask_swap (x z i : Nat) :
    writeMask x i (z.testBit i) = flipMask x i (Bool.xor (x.testBit i) (z.testBit i)) := rfl

theorem writeMask_other (x i j : Nat) (b : Bool) (h : i ≠ j) :
    (writeMask x i b).testBit j = x.testBit j := by
  exact toggleMask_other x i j _ h

theorem scalarStep_eq {n : Nat} (op : WideOp n) (a : Packed) :
    scalarStep op a = packedStep op a := by
  cases op with
  | one g i =>
    cases g <;>
      simp [scalarStep,packedStep,SingleGate.localGate,propagate,writeMask_keep,writeMask_flip,
        writeMask_swap,Bool.xor_comm] <;>
      rw [Bool.xor_comm (a.x.testBit i.val) (a.z.testBit i.val),writeMask_flip]
  | cx p =>
    have hne : p.c.val ≠ p.t.val := fun h => p.distinct (Fin.ext h)
    have hne' : p.t.val ≠ p.c.val := Ne.symm hne
    have hz : writeMask (writeMask a.z p.c.val (Bool.xor (a.z.testBit p.c.val) (a.z.testBit p.t.val)))
        p.t.val (a.z.testBit p.t.val) =
        writeMask a.z p.c.val (Bool.xor (a.z.testBit p.c.val) (a.z.testBit p.t.val)) := by
      conv => lhs; arg 3; rw [← writeMask_other a.z p.c.val p.t.val
        (Bool.xor (a.z.testBit p.c.val) (a.z.testBit p.t.val)) hne]
      exact writeMask_keep _ _
    have hzFlip : writeMask (flipMask a.z p.c.val (a.z.testBit p.t.val))
        p.t.val (a.z.testBit p.t.val) =
        flipMask a.z p.c.val (a.z.testBit p.t.val) := by
      simpa only [writeMask_flip] using hz
    simp [scalarStep,packedStep,propagate,writePairMask,writeMask_keep,writeMask_flip,hzFlip]

theorem scalarStep_refines {n : Nat} (op : WideOp n) (a : Packed) :
    unpack (scalarStep op a) = wideStep op (unpack a) := by
  rw [scalarStep_eq,packedStep_refines]

#print axioms xor_cancel_target
#print axioms writeMask_keep
#print axioms writeMask_flip
#print axioms writeMask_swap
#print axioms writeMask_other
#print axioms scalarStep_eq
#print axioms scalarStep_refines
end QContractResearch

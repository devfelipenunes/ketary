import PackedRefinement
namespace QContractResearch

-- Compact certificate checking over nonnegative packed masks. The
-- accepted packed equality is stronger than equality after projection.
def packedEq (a b : Packed) : Bool :=
  decide (a.x = b.x ∧ a.z = b.z ∧ a.negative = b.negative)

theorem packedEq_sound (a b : Packed) (h : packedEq a b = true) : a = b := by
  cases a; cases b
  simpa [packedEq, Packed.mk.injEq] using h

theorem packedEq_refl (a : Packed) : packedEq a a = true := by
  simp [packedEq]

def packedTrace {n : Nat} (ops : List (WideOp n)) (a : Packed) : List Packed :=
  match ops with
  | [] => []
  | op :: rest => let b := packedStep op a; b :: packedTrace rest b

def checkPackedTrace {n : Nat} (ops : List (WideOp n)) (a : Packed)
    (states : List Packed) (goal : Packed) : Bool :=
  match ops, states with
  | [], [] => packedEq a goal
  | op :: rest, b :: bs => packedEq (packedStep op a) b && checkPackedTrace rest b bs goal
  | _, _ => false

theorem checkPackedTrace_sound {n : Nat} (ops : List (WideOp n)) (a : Packed)
    (states : List Packed) (goal : Packed)
    (h : checkPackedTrace ops a states goal = true) : packedWalk ops a = goal := by
  induction ops generalizing a states with
  | nil =>
    cases states with
    | nil => exact packedEq_sound a goal h
    | cons b bs => simp [checkPackedTrace] at h
  | cons op rest ih =>
    cases states with
    | nil => simp [checkPackedTrace] at h
    | cons b bs =>
      have hh : packedEq (packedStep op a) b = true ∧ checkPackedTrace rest b bs goal = true := by
        simpa [checkPackedTrace, Bool.and_eq_true] using h
      have he := packedEq_sound (packedStep op a) b hh.1
      simpa [packedWalk,he] using ih b bs hh.2

theorem checkPackedTrace_complete {n : Nat} (ops : List (WideOp n)) (a : Packed) :
    checkPackedTrace ops a (packedTrace ops a) (packedWalk ops a) = true := by
  induction ops generalizing a with
  | nil => exact packedEq_refl a
  | cons op rest ih => simp [checkPackedTrace,packedTrace,packedWalk,packedEq_refl,ih]

def checkPackedCertificate {n : Nat} (ops : List (WideOp n)) (a goal : Packed)
    (states : List Packed) (budget : Nat) : Bool :=
  decide (ops.length ≤ budget) && checkPackedTrace ops a states goal

theorem packedCertificate_refines {n : Nat} (ops : List (WideOp n)) (a goal : Packed)
    (states : List Packed) (budget : Nat)
    (h : checkPackedCertificate ops a goal states budget = true) :
    wideWalk ops (unpack a) = unpack goal ∧ ops.length ≤ budget := by
  have hh : ops.length ≤ budget ∧ checkPackedTrace ops a states goal = true := by
    simpa [checkPackedCertificate,Bool.and_eq_true] using h
  have he := checkPackedTrace_sound ops a states goal hh.2
  exact ⟨by rw [← packedWalk_refines, he],hh.1⟩

theorem packedCertificate_complete {n : Nat} (ops : List (WideOp n)) (a : Packed)
    (budget : Nat) (h : ops.length ≤ budget) :
    checkPackedCertificate ops a (packedWalk ops a) (packedTrace ops a) budget = true := by
  simp [checkPackedCertificate,h,checkPackedTrace_complete]

-- Matched Lean-only measurements: identical program, observable,
-- expected result, budget and trace after projection; no serialization.
-- Both representations are constructed before timing; this does not
-- measure parsing, production, compiler or theorem checking.
def benchPacked (n : Nat) (h : 0 < n) : IO Unit := do
  for copies in [1,2,4] do
    let ops := (List.replicate copies (wideFixtureOps n h)).flatten
    let a : Packed := ⟨2^(n-1),2^(n-1),true⟩
    let goal := packedWalk ops a
    let states := packedTrace ops a
    let wa : WidePauli n := unpack a
    let wg : WidePauli n := unpack goal
    let ws : List (WidePauli n) := states.map unpack
    let bad := {goal with negative := !goal.negative}
    if !checkPackedCertificate ops a goal states ops.length ||
        !checkWideCertificate ops wa wg ws ops.length ||
        checkPackedCertificate ops a bad states ops.length ||
        checkPackedCertificate ops a goal (states.drop 1) ops.length ||
        checkPackedCertificate ops a goal states (ops.length-1) then
      throw (IO.userError "packed certificate control failed")
    for iteration in List.range 5 do
      let start ← IO.monoNanosNow
      let ok := checkPackedCertificate ops a goal states ops.length
      if !ok then throw (IO.userError "packed certificate rejected")
      let packedElapsed := (← IO.monoNanosNow) - start
      let startWide ← IO.monoNanosNow
      let okWide := checkWideCertificate ops wa wg ws ops.length
      if !okWide then throw (IO.userError "wide certificate rejected")
      let wideElapsed := (← IO.monoNanosNow) - startWide
      IO.println s!"PACKED_BENCH_NS,{n},{ops.length},{iteration},{packedElapsed},{wideElapsed}"

#eval benchPacked 8 (by decide)
#eval benchPacked 64 (by decide)
#eval benchPacked 1024 (by decide)

-- Reuse the established mixed-wire fixture family and emit actual
-- compact masks for comparison against the frozen scalar Python core.
def packedMaskRow (a : Packed) : String := s!"{a.x},{a.z},{bit a.negative}"

def exportPacked (n : Nat) (h : 0 < n) : IO Unit := do
  let ops := wideFixtureOps n h
  let names := String.intercalate ";" (ops.map wideOpName)
  let high := 2^(n-1)
  for seed in [0,1,2,3,5,7,11,19] do
    let a : Packed := ⟨(seed*17+high)%(2^n),(seed*23+high)%(2^n),seed%2==1⟩
    let goal := packedWalk ops a
    let rows := packedTrace ops a
    if !checkPackedCertificate ops a goal rows ops.length then throw (IO.userError "packed fixture")
    IO.println s!"PACKED_ROW,{n},{names},{packedMaskRow a},{packedMaskRow goal},{String.intercalate ";" (rows.map packedMaskRow)}"

#eval exportPacked 1 (by decide)
#eval exportPacked 3 (by decide)
#eval exportPacked 8 (by decide)
#eval exportPacked 64 (by decide)
#eval exportPacked 128 (by decide)
#eval exportPacked 1024 (by decide)

#print axioms packedEq_sound
#print axioms packedEq_refl
#print axioms checkPackedTrace_sound
#print axioms checkPackedTrace_complete
#print axioms packedCertificate_refines
#print axioms packedCertificate_complete
end QContractResearch

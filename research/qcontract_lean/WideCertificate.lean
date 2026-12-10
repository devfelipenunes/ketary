import WidePauli

namespace QContractResearch

-- The checker receives the expected operation list, start and goal from
-- outside the witness. There is no attacker-controlled replacement program.
-- This is a typed bit-level model, not the installed Python JSON verifier.
def wideEq {n : Nat} (a b : WidePauli n) : Bool :=
  decide (a.negative = b.negative) &&
    (List.finRange n).all (fun i => decide (a.x i = b.x i ∧ a.z i = b.z i))

theorem wideEq_sound {n : Nat} (a b : WidePauli n)
    (h : wideEq a b = true) : a = b := by
  have hh : a.negative = b.negative ∧
      ∀ i ∈ List.finRange n, a.x i = b.x i ∧ a.z i = b.z i := by
    simpa [wideEq, Bool.and_eq_true, List.all_eq_true] using h
  have hx : a.x = b.x := by
    funext i
    exact (hh.2 i (by simp)).1
  have hz : a.z = b.z := by
    funext i
    exact (hh.2 i (by simp)).2
  cases a
  cases b
  simp_all

theorem wideEq_refl {n : Nat} (a : WidePauli n) : wideEq a a = true := by
  simp [wideEq, List.all_eq_true]

def wideTrace {n : Nat} (steps : List (WideOp n)) (a : WidePauli n) : List (WidePauli n) :=
  match steps with
  | [] => []
  | g :: gs => let b := wideStep g a; b :: wideTrace gs b

def checkWideTrace {n : Nat} (steps : List (WideOp n)) (a : WidePauli n)
    (states : List (WidePauli n)) (goal : WidePauli n) : Bool :=
  match steps, states with
  | [], [] => wideEq a goal
  | g :: gs, b :: bs => wideEq (wideStep g a) b && checkWideTrace gs b bs goal
  | _, _ => false

theorem checkWideTrace_sound {n : Nat} (steps : List (WideOp n))
    (a : WidePauli n) (states : List (WidePauli n)) (goal : WidePauli n)
    (h : checkWideTrace steps a states goal = true) : wideWalk steps a = goal := by
  induction steps generalizing a states with
  | nil =>
    cases states with
    | nil => exact wideEq_sound a goal h
    | cons b bs => simp [checkWideTrace] at h
  | cons g gs ih =>
    cases states with
    | nil => simp [checkWideTrace] at h
    | cons b bs =>
      have hh : wideEq (wideStep g a) b = true ∧ checkWideTrace gs b bs goal = true := by
        simpa [checkWideTrace, Bool.and_eq_true] using h
      have heq := wideEq_sound (wideStep g a) b hh.1
      simpa [wideWalk, heq] using ih b bs hh.2

theorem checkWideTrace_complete {n : Nat} (steps : List (WideOp n)) (a : WidePauli n) :
    checkWideTrace steps a (wideTrace steps a) (wideWalk steps a) = true := by
  induction steps generalizing a with
  | nil => exact wideEq_refl a
  | cons g gs ih => simp [checkWideTrace, wideTrace, wideWalk, wideEq_refl, ih]

theorem wideTrace_length {n : Nat} (steps : List (WideOp n)) (a : WidePauli n)
    (states : List (WidePauli n)) (goal : WidePauli n)
    (h : checkWideTrace steps a states goal = true) : states.length = steps.length := by
  induction steps generalizing a states with
  | nil =>
    cases states with
    | nil => rfl
    | cons b bs => simp [checkWideTrace] at h
  | cons g gs ih =>
    cases states with
    | nil => simp [checkWideTrace] at h
    | cons b bs =>
      have hh : wideEq (wideStep g a) b = true ∧ checkWideTrace gs b bs goal = true := by
        simpa [checkWideTrace, Bool.and_eq_true] using h
      simp [ih b bs hh.2]

def checkWideCertificate {n : Nat} (steps : List (WideOp n)) (a goal : WidePauli n)
    (states : List (WidePauli n)) (budget : Nat) : Bool :=
  decide (steps.length ≤ budget) && checkWideTrace steps a states goal

theorem wideCertificate_sound {n : Nat} (steps : List (WideOp n))
    (a goal : WidePauli n) (states : List (WidePauli n)) (budget : Nat)
    (h : checkWideCertificate steps a goal states budget = true) :
    wideWalk steps a = goal ∧ states.length = steps.length ∧ states.length ≤ budget := by
  have hh : steps.length ≤ budget ∧ checkWideTrace steps a states goal = true := by
    simpa [checkWideCertificate, Bool.and_eq_true] using h
  have hl := wideTrace_length steps a states goal hh.2
  exact ⟨checkWideTrace_sound steps a states goal hh.2, hl, hl ▸ hh.1⟩

theorem wideCertificate_complete {n : Nat} (steps : List (WideOp n))
    (a : WidePauli n) (budget : Nat) (h : steps.length ≤ budget) :
    checkWideCertificate steps a (wideWalk steps a) (wideTrace steps a) budget = true := by
  simp [checkWideCertificate, h, checkWideTrace_complete]

theorem wideCertificate_reject_wrong_goal {n : Nat} (steps : List (WideOp n))
    (a goal : WidePauli n) (states : List (WidePauli n)) (budget : Nat)
    (h : wideWalk steps a ≠ goal) :
    checkWideCertificate steps a goal states budget = false := by
  cases hc : checkWideCertificate steps a goal states budget with
  | false => rfl
  | true => exact False.elim (h (wideCertificate_sound steps a goal states budget hc).1)

theorem wideCertificate_reject_budget {n : Nat} (steps : List (WideOp n))
    (a goal : WidePauli n) (states : List (WidePauli n)) (budget : Nat)
    (h : budget < steps.length) :
    checkWideCertificate steps a goal states budget = false := by
  cases hc : checkWideCertificate steps a goal states budget with
  | false => rfl
  | true =>
    have hh := wideCertificate_sound steps a goal states budget hc
    omega

-- Mixed-wire lists; first entry is the last executed gate.
def wideFixtureOps (n : Nat) (h : 0 < n) : List (WideOp n) :=
  let first : Fin n := ⟨0,h⟩
  let last : Fin n := ⟨n-1,by omega⟩
  let middle : Fin n := ⟨n/2,by omega⟩
  [.one .h first,.one .s last] ++
    (if hd : first ≠ last then [.cx ⟨first,last,hd⟩] else []) ++
    [.one .x middle,.one .sdg first] ++
    (if hd : last ≠ middle then [.cx ⟨last,middle,hd⟩] else []) ++
    [.one .z last]

def wideOpName {n : Nat} : WideOp n → String
  | .one g i => s!"{gateName g.localGate}:{i.val}"
  | .cx p => s!"cx:{p.c.val}:{p.t.val}"

def exportWideCertificates (n : Nat) (h : 0 < n) : IO Unit := do
  let gs := wideFixtureOps n h
  let high := 2^(n-1)
  let mask := 2^n
  for seed in [0,1,2,3,5,7,11,19] do
    let a := decodeMasks n ((seed*17+high)%mask) ((seed*23+high)%mask) (seed%2==1)
    let goal := wideWalk gs a
    let states := wideTrace gs a
    let bad := {goal with negative := !goal.negative}
    let accepted := checkWideCertificate gs a goal states gs.length
    let wrong := checkWideCertificate gs a bad states gs.length
    let over := checkWideCertificate gs a goal states (gs.length-1)
    let short := checkWideCertificate gs a goal (states.drop 1) gs.length
    let ops := String.intercalate ";" (gs.map wideOpName)
    let rows := String.intercalate ";" (states.map maskRow)
    IO.println s!"WIDE_CERT,{n},{ops},{maskRow a},{maskRow goal},{accepted},{wrong},{over},{short},{rows}"

#eval exportWideCertificates 1 (by decide)
#eval exportWideCertificates 3 (by decide)
#eval exportWideCertificates 8 (by decide)
#eval exportWideCertificates 64 (by decide)
#eval exportWideCertificates 128 (by decide)
#eval exportWideCertificates 1024 (by decide)

#print axioms wideEq_sound
#print axioms wideEq_refl
#print axioms checkWideTrace_sound
#print axioms checkWideTrace_complete
#print axioms wideTrace_length
#print axioms wideCertificate_sound
#print axioms wideCertificate_complete
#print axioms wideCertificate_reject_wrong_goal
#print axioms wideCertificate_reject_budget

end QContractResearch

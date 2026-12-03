import LocalPauli

namespace QContractResearch

-- Exact Gaussian-integer coordinates. H is represented by its unnormalized
-- integer matrix; the nonzero normalization scalar cancels in intertwining.
-- Coordinate order is |00>, |01>, |10>, |11> (c is least significant).
structure GI where
  re : Int
  im : Int
  deriving DecidableEq, Repr

def gzero : GI := ⟨0,0⟩
def gone : GI := ⟨1,0⟩
def gadd (a b : GI) : GI := ⟨a.re+b.re,a.im+b.im⟩
def gneg (a : GI) : GI := ⟨-a.re,-a.im⟩
def gsub (a b : GI) : GI := gadd a (gneg b)
def gi (a : GI) : GI := ⟨-a.im,a.re⟩
def gphase (n : Nat) (a : GI) : GI :=
  match n % 4 with
  | 0 => a
  | 1 => gi a
  | 2 => gneg a
  | _ => gneg (gi a)

structure Vec4 where
  v00 : GI
  v01 : GI
  v10 : GI
  v11 : GI
  deriving DecidableEq, Repr

def basisVec (c t : Bool) : Vec4 :=
  ⟨if !c && !t then gone else gzero,
   if c && !t then gone else gzero,
   if !c && t then gone else gzero,
   if c && t then gone else gzero⟩

def signIf (b : Bool) (a : GI) : GI := if b then gneg a else a

-- i^phase X^x Z^z acting on basis coordinates.
def applyWord (a : Word) (v : Vec4) : Vec4 :=
  let z : Vec4 := ⟨v.v00,signIf a.zc v.v01,signIf a.zt v.v10,
                  signIf (Bool.xor a.zc a.zt) v.v11⟩
  let x : Vec4 := if a.xc then ⟨z.v01,z.v00,z.v11,z.v10⟩ else z
  let y : Vec4 := if a.xt then ⟨x.v10,x.v11,x.v00,x.v01⟩ else x
  ⟨gphase a.phase y.v00,gphase a.phase y.v01,gphase a.phase y.v10,gphase a.phase y.v11⟩

-- Direct gate matrices, independent of the signed-mask propagation rules.
def applyGate (g : Gate) (v : Vec4) : Vec4 :=
  match g with
  | .h => ⟨gadd v.v00 v.v01,gsub v.v00 v.v01,gadd v.v10 v.v11,gsub v.v10 v.v11⟩
  | .s => ⟨v.v00,gi v.v01,v.v10,gi v.v11⟩
  | .sdg => ⟨v.v00,gneg (gi v.v01),v.v10,gneg (gi v.v11)⟩
  | .x => ⟨v.v01,v.v00,v.v11,v.v10⟩
  | .z => ⟨v.v00,gneg v.v01,v.v10,gneg v.v11⟩
  | .cx => ⟨v.v00,v.v11,v.v10,v.v01⟩

-- U A = B U, for A = propagate g B. Equality of all basis columns.
-- This is a finite exact local matrix model, not a complex-matrix embedding
-- theorem or a proof of the concrete Python implementation.
set_option maxHeartbeats 20000000 in
set_option maxRecDepth 4096 in
theorem local_basis_intertwine (g : Gate) (a : Signed) (c t : Bool) :
    applyGate g (applyWord (encode (propagate g a)) (basisVec c t)) =
      applyWord (encode a) (applyGate g (basisVec c t)) := by
  cases a with
  | mk xc xt zc zt negative =>
    cases g <;> cases xc <;> cases xt <;> cases zc <;> cases zt <;>
      cases negative <;> cases c <;> cases t <;> decide

-- Gate list is in backward traversal order (reverse of execution order).
def walk (steps : List Gate) (start : Signed) : Signed :=
  match steps with
  | [] => start
  | g :: gs => walk gs (propagate g start)

def trace (steps : List Gate) (start : Signed) : List Signed :=
  match steps with
  | [] => []
  | g :: gs => let next := propagate g start; next :: trace gs next

def checkSteps (steps : List Gate) (start : Signed) (states : List Signed) (goal : Signed) : Bool :=
  match steps, states with
  | [], [] => decide (start = goal)
  | g :: gs, next :: ns =>
      decide (propagate g start = next) && checkSteps gs next ns goal
  | _, _ => false

theorem walk_append (a b : List Gate) (s : Signed) :
    walk (a ++ b) s = walk b (walk a s) := by
  induction a generalizing s with
  | nil => rfl
  | cons g gs ih => simp [walk, ih]

theorem checkSteps_sound (steps : List Gate) (start : Signed) (states : List Signed) (goal : Signed)
    (h : checkSteps steps start states goal = true) :
    walk steps start = goal := by
  induction steps generalizing start states with
  | nil =>
    cases states with
    | nil => simpa [checkSteps, walk] using h
    | cons y ys => simp [checkSteps] at h
  | cons g gs ih =>
    cases states with
    | nil => simp [checkSteps] at h
    | cons y ys =>
      have hh : propagate g start = y ∧ checkSteps gs y ys goal = true := by
        simpa [checkSteps, Bool.and_eq_true] using h
      simpa [walk, hh.1] using ih y ys hh.2

theorem checkSteps_complete (steps : List Gate) (s : Signed) :
    checkSteps steps s (trace steps s) (walk steps s) = true := by
  induction steps generalizing s with
  | nil => simp [checkSteps, trace, walk]
  | cons g gs ih => simp [checkSteps, trace, walk, ih]

structure Certificate where
  steps : List Gate
  start : Signed
  goal : Signed
  states : List Signed

-- Structural identity, not a theorem about SHA-256 or JSON decoding.
def checkCertificate (steps : List Gate) (start goal : Signed) (budget : Nat)
    (cert : Certificate) : Bool :=
  decide (cert.steps = steps ∧ cert.start = start ∧ cert.goal = goal ∧ steps.length ≤ budget)
    && checkSteps steps start cert.states goal

theorem certificate_sound (steps : List Gate) (start goal : Signed) (budget : Nat)
    (cert : Certificate) (h : checkCertificate steps start goal budget cert = true) :
    walk steps start = goal := by
  have hh : (cert.steps = steps ∧ cert.start = start ∧ cert.goal = goal ∧ steps.length ≤ budget) ∧
      checkSteps steps start cert.states goal = true := by
    simpa [checkCertificate, Bool.and_eq_true] using h
  exact checkSteps_sound steps start cert.states goal hh.2

theorem certificate_binding (steps : List Gate) (start goal : Signed) (budget : Nat)
    (cert : Certificate) (h : checkCertificate steps start goal budget cert = true) :
    cert.steps = steps ∧ cert.start = start ∧ cert.goal = goal ∧ steps.length ≤ budget := by
  have hh : (cert.steps = steps ∧ cert.start = start ∧ cert.goal = goal ∧ steps.length ≤ budget) ∧
      checkSteps steps start cert.states goal = true := by
    simpa [checkCertificate, Bool.and_eq_true] using h
  exact hh.1

def makeCertificate (steps : List Gate) (s : Signed) : Certificate :=
  ⟨steps,s,walk steps s,trace steps s⟩

theorem certificate_complete (steps : List Gate) (s : Signed) (budget : Nat)
    (h : steps.length ≤ budget) :
    checkCertificate steps s (walk steps s) budget (makeCertificate steps s) = true := by
  simp [checkCertificate, makeCertificate, h, checkSteps_complete]

def sample : Signed := ⟨true,false,false,false,false⟩
def sampleCert : Certificate := makeCertificate [.h,.s,.cx] sample
example : checkCertificate [.h,.s,.cx] sample sampleCert.goal 3 sampleCert = true := by decide
example : checkCertificate [.h,.s,.cx] sample sampleCert.goal 2 sampleCert = false := by decide
example : checkCertificate [.s,.h,.cx] sample sampleCert.goal 3 sampleCert = false := by decide
example : checkCertificate [.h,.s,.cx] sample sampleCert.goal 3
    {sampleCert with states := []} = false := by decide
example : checkCertificate [.h,.s,.cx] sample
    {sampleCert.goal with negative := !sampleCert.goal.negative} 3 sampleCert = false := by decide
example : checkCertificate [.h,.s,.cx] sample sampleCert.goal 3
    {sampleCert with start := {sample with negative := true}} = false := by decide

def sequences : List (List Gate) :=
  [[],[.h],[.s],[.sdg],[.x],[.z],[.cx],[.h,.s],[.s,.h],[.cx,.h,.cx],
   [.s,.sdg,.cx,.x],[.h,.cx,.s,.z,.sdg,.h]]

def exportCertificateFixtures : IO Unit := do
  for gs in sequences do
    for xc in [false,true] do
      for xt in [false,true] do
        for zc in [false,true] do
          for zt in [false,true] do
            for neg in [false,true] do
              let a : Signed := ⟨xc,xt,zc,zt,neg⟩
              let cert := makeCertificate gs a
              let names := String.intercalate ":" (gs.map gateName)
              let states := String.intercalate ";" (cert.states.map bits)
              IO.println s!"CERT_ROW,{names},{bits a},{bits cert.goal},{checkCertificate gs a cert.goal gs.length cert},{states}"

#eval exportCertificateFixtures
#print axioms local_basis_intertwine
#print axioms walk_append
#print axioms checkSteps_sound
#print axioms checkSteps_complete
#print axioms certificate_sound
#print axioms certificate_binding
#print axioms certificate_complete

end QContractResearch

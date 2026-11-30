import Lean
namespace QContractExactLocal
-- Gaussian integers; H uses unnormalized matrix to avoid irrational arithmetic.
structure G where
  re : Int
  im : Int
  deriving DecidableEq, Repr
def ga (a b : G) : G := ⟨a.re+b.re,a.im+b.im⟩
def gm (a b : G) : G := ⟨a.re*b.re-a.im*b.im,a.re*b.im+a.im*b.re⟩
def gn (a : G) : G := ⟨-a.re,-a.im⟩
def gc (a : G) : G := ⟨a.re,-a.im⟩
def zero : G := ⟨0,0⟩
def one : G := ⟨1,0⟩
def ii : G := ⟨0,1⟩
structure Mat where
  a : G
  b : G
  c : G
  d : G
  deriving DecidableEq, Repr
def mm (u v : Mat) : Mat :=
  ⟨ga (gm u.a v.a) (gm u.b v.c),ga (gm u.a v.b) (gm u.b v.d),
   ga (gm u.c v.a) (gm u.d v.c),ga (gm u.c v.b) (gm u.d v.d)⟩
def adj (u : Mat) : Mat := ⟨gc u.a,gc u.c,gc u.b,gc u.d⟩
def scale (k : G) (u : Mat) : Mat := ⟨gm k u.a,gm k u.b,gm k u.c,gm k u.d⟩
def ident : Mat := ⟨one,zero,zero,one⟩
def px : Mat := ⟨zero,one,one,zero⟩
def py : Mat := ⟨zero,gn ii,ii,zero⟩
def pz : Mat := ⟨one,zero,zero,gn one⟩
def had : Mat := ⟨one,one,one,gn one⟩
def phase : Mat := ⟨one,zero,zero,ii⟩
def pauli (x z neg : Bool) : Mat :=
  let p := if x then (if z then py else px) else (if z then pz else ident)
  if neg then scale (gn one) p else p
def conj (u p : Mat) : Mat := mm (adj u) (mm p u)
theorem exact_hadamard (x z n : Bool) :
    conj had (pauli x z n) =
      scale ⟨2,0⟩ (pauli z x (Bool.xor n (x && z))) := by
  cases x <;> cases z <;> cases n <;> decide
theorem exact_phase (x z n : Bool) :
    conj phase (pauli x z n) =
      pauli x (Bool.xor z x) (Bool.xor n (x && !z)) := by
  cases x <;> cases z <;> cases n <;> decide
theorem exact_inverse_phase (x z n : Bool) :
    conj (adj phase) (pauli x z n) =
      pauli x (Bool.xor z x) (Bool.xor n (x && z)) := by
  cases x <;> cases z <;> cases n <;> decide
theorem exact_x (x z n : Bool) :
    conj px (pauli x z n) = pauli x z (Bool.xor n z) := by
  cases x <;> cases z <;> cases n <;> decide
theorem exact_z (x z n : Bool) :
    conj pz (pauli x z n) = pauli x z (Bool.xor n x) := by
  cases x <;> cases z <;> cases n <;> decide
theorem had_norm : mm (adj had) had = scale ⟨2,0⟩ ident := by decide
theorem phase_norm : mm (adj phase) phase = ident := by decide
#print axioms exact_hadamard
#print axioms exact_phase
#print axioms exact_inverse_phase
#print axioms exact_x
#print axioms exact_z
#print axioms had_norm
#print axioms phase_norm
end QContractExactLocal

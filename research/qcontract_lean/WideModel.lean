import Lean
namespace QContractWideModel
structure Wide (n : Nat) where
  x : Fin n → Bool
  z : Fin n → Bool
  neg : Bool
def writeBit {n : Nat} (f : Fin n → Bool) (i : Fin n) (b : Bool) : Fin n → Bool :=
  fun j => if j = i then b else f j
def hGate {n : Nat} (a : Wide n) (i : Fin n) : Wide n :=
  ⟨writeBit a.x i (a.z i), writeBit a.z i (a.x i),
   Bool.xor a.neg (a.x i && a.z i)⟩
def cxGate {n : Nat} (a : Wide n) (c t : Fin n) : Wide n :=
  ⟨writeBit a.x t (Bool.xor (a.x t) (a.x c)),
   writeBit a.z c (Bool.xor (a.z c) (a.z t)),
   Bool.xor a.neg (a.x c && a.z t && !(Bool.xor (a.x t) (a.z c)))⟩
theorem h_untouched {n : Nat} (a : Wide n) (i j : Fin n) (h : j ≠ i) :
    (hGate a i).x j = a.x j ∧ (hGate a i).z j = a.z j := by
  simp [hGate, writeBit, h]
theorem h_local {n : Nat} (a : Wide n) (i : Fin n) :
    (hGate a i).x i = a.z i ∧ (hGate a i).z i = a.x i := by
  simp [hGate, writeBit]
theorem cx_untouched {n : Nat} (a : Wide n) (c t j : Fin n)
    (hc : j ≠ c) (ht : j ≠ t) :
    (cxGate a c t).x j = a.x j ∧ (cxGate a c t).z j = a.z j := by
  simp [cxGate, writeBit, hc, ht]
theorem cx_local {n : Nat} (a : Wide n) (c t : Fin n) (h : c ≠ t) :
    (cxGate a c t).x c = a.x c ∧
    (cxGate a c t).x t = Bool.xor (a.x t) (a.x c) ∧
    (cxGate a c t).z c = Bool.xor (a.z c) (a.z t) ∧
    (cxGate a c t).z t = a.z t := by
  have ht : t ≠ c := Ne.symm h
  simp [cxGate, writeBit, h, ht]

-- Integer fields after syntactic decoding; not a JSON parser.
structure RawMask where
  width : Nat
  x : Nat
  z : Nat
  sign : Nat
  deriving DecidableEq, Repr
def maskValid (r : RawMask) : Prop :=
  1 ≤ r.width ∧ r.width ≤ 1024 ∧ r.x < 2^r.width ∧ r.z < 2^r.width ∧ r.sign ≤ 1
instance (r : RawMask) : Decidable (maskValid r) := by
  unfold maskValid
  infer_instance
def decodeMask (r : RawMask) : Option {v : RawMask // maskValid v} :=
  if h : maskValid r then some ⟨r,h⟩ else none
theorem decode_valid (r : RawMask) (h : maskValid r) :
    decodeMask r = some ⟨r,h⟩ := by simp [decodeMask,h]
theorem decode_invalid (r : RawMask) (h : ¬ maskValid r) :
    decodeMask r = none := by simp [decodeMask,h]
theorem decode_preserves (r : RawMask) (v : {v : RawMask // maskValid v})
    (h : decodeMask r = some v) : v.val = r := by
  unfold decodeMask at h
  split at h
  next hv =>
    have eq := Option.some.inj h
    exact (congrArg Subtype.val eq).symm
  next hn => contradiction
def encodeBits : List Bool → Nat
  | [] => 0
  | b :: bs => (if b then 1 else 0) + 2 * encodeBits bs
theorem encode_bound (bs : List Bool) : encodeBits bs < 2^bs.length := by
  induction bs with
  | nil => decide
  | cons b bs ih =>
    cases b <;> simp [encodeBits, Nat.pow_succ] <;> omega
def row (w x z s : Nat) : String :=
  s!"MASK_ROW|{w}|{x}|{z}|{s}|{decide (maskValid ⟨w,x,z,s⟩)}"
def rows : List String :=
  List.flatMap (fun w : Nat =>
    let ms := [0,1,2^w-1,2^w]
    List.flatMap (fun x : Nat =>
      List.flatMap (fun z : Nat =>
        List.map (row w x z) [0,1,2]) ms) ms) [0,1,2,8,64,128,1024,1025]
#eval IO.println (String.intercalate "\n" rows)
#print axioms h_untouched
#print axioms h_local
#print axioms cx_untouched
#print axioms cx_local
#print axioms decode_valid
#print axioms decode_invalid
#print axioms decode_preserves
#print axioms encode_bound
end QContractWideModel

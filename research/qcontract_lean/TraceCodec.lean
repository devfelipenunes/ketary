import LocalPauli
namespace QContractTraceCodec
open QContractResearch
structure Row where
  x : Nat
  z : Nat
  sign : Nat
  deriving DecidableEq, Repr
-- Abstract flat numeric token grammar; not a JSON lexer/parser.
def encodeTokens : List Row → List Nat
  | [] => []
  | r :: rs => r.x :: r.z :: r.sign :: encodeTokens rs
def parseTokens : List Nat → Option (List Row)
  | [] => some []
  | x :: z :: s :: tail =>
    (parseTokens tail).map (fun rs => ⟨x,z,s⟩ :: rs)
  | _ => none
theorem token_roundtrip (rs : List Row) : parseTokens (encodeTokens rs) = some rs := by
  induction rs with
  | nil => rfl
  | cons r rs ih =>
    cases r
    simp [encodeTokens,parseTokens,ih]
theorem token_injective (a b : List Row) (h : encodeTokens a = encodeTokens b) : a = b := by
  have h' := congrArg parseTokens h
  rw [token_roundtrip,token_roundtrip] at h'
  exact Option.some.inj h'
theorem token_length (rs : List Row) : (encodeTokens rs).length = 3 * rs.length := by
  induction rs with
  | nil => rfl
  | cons r rs ih => simp [encodeTokens,ih,Nat.mul_succ,Nat.add_assoc]
def toRow (a : Signed) : Row :=
  ⟨bit a.xc + 2*bit a.xt,bit a.zc + 2*bit a.zt,bit a.negative⟩
-- Concrete canonical JSON fragment renderer for numeric trace arrays.
-- Only finite byte conformance is checked against Python, not a formal byte theorem.
def rowJSON (r : Row) : String := s!"[{r.x},{r.z},{r.sign}]"
def traceJSON (rs : List Row) : String :=
  "[" ++ String.intercalate "," (rs.map rowJSON) ++ "]"
def exportJSON : IO Unit := do
  for g in [Gate.h,.s,.sdg,.x,.z,.cx] do
    for xc in [false,true] do
      for xt in [false,true] do
        for zc in [false,true] do
          for zt in [false,true] do
            for neg in [false,true] do
              let a : Signed := ⟨xc,xt,zc,zt,neg⟩
              IO.println s!"JSON_ROW|{gateName g}|{bits a}|{traceJSON [(toRow (propagate g a))]}"
  for w in [1,2,64,1024] do
    let rs : List Row := [⟨0,0,0⟩,⟨2^w-1,0,1⟩,⟨0,2^w-1,0⟩,⟨2^w-1,2^w-1,1⟩]
    IO.println s!"JSON_WIDE|{w}|{traceJSON rs}"
#eval exportJSON
#print axioms token_roundtrip
#print axioms token_injective
#print axioms token_length
end QContractTraceCodec

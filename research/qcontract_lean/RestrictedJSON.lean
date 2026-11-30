import TraceCodec
namespace QContractRestrictedJSON
open QContractTraceCodec
-- Tokens have already been lexed; numbers are natural values, not decimal strings.
inductive Tok where
  | lb | rb | comma | num (n : Nat)
  deriving DecidableEq, Repr
def rowTokens (r : Row) : List Tok :=
  [.lb,.num r.x,.comma,.num r.z,.comma,.num r.sign,.rb]
def tailTokens : List Row → List Tok
  | [] => [.rb]
  | r :: rs => .comma :: rowTokens r ++ tailTokens rs
def traceTokens : List Row → List Tok
  | [] => [.lb,.rb]
  | r :: rs => .lb :: rowTokens r ++ tailTokens rs
def parseTail : List Tok → Option (List Row)
  | [.rb] => some []
  | .comma :: .lb :: .num x :: .comma :: .num z :: .comma :: .num s :: .rb :: ts =>
    (parseTail ts).map (fun rs => ⟨x,z,s⟩ :: rs)
  | _ => none
def parseTrace : List Tok → Option (List Row)
  | [.lb,.rb] => some []
  | .lb :: .lb :: .num x :: .comma :: .num z :: .comma :: .num s :: .rb :: ts =>
    (parseTail ts).map (fun rs => ⟨x,z,s⟩ :: rs)
  | _ => none
theorem tail_roundtrip (rs : List Row) : parseTail (tailTokens rs) = some rs := by
  induction rs with
  | nil => rfl
  | cons r rs ih =>
    cases r
    simp [tailTokens,rowTokens,parseTail,ih]
theorem trace_roundtrip (rs : List Row) : parseTrace (traceTokens rs) = some rs := by
  cases rs with
  | nil => rfl
  | cons r rs =>
    cases r
    simp [traceTokens,rowTokens,parseTrace,tail_roundtrip]
def parseCanonical (ts : List Tok) : Option (List Row) :=
  match parseTrace ts with
  | none => none
  | some rs => if traceTokens rs = ts then some rs else none
theorem canonical_roundtrip (rs : List Row) : parseCanonical (traceTokens rs) = some rs := by
  simp [parseCanonical,trace_roundtrip]
theorem canonical_sound (ts : List Tok) (rs : List Row)
    (h : parseCanonical ts = some rs) : traceTokens rs = ts := by
  unfold parseCanonical at h
  split at h
  next => contradiction
  next rows =>
    split at h
    next he =>
      have hr := Option.some.inj h
      simpa [← hr] using he
    next => contradiction
def render (t : Tok) : String :=
  match t with
  | .lb => "["
  | .rb => "]"
  | .comma => ","
  | .num n => toString n
def renderTrace (rs : List Row) : String :=
  String.intercalate "" ((traceTokens rs).map render)
def exportGrammar : IO Unit := do
  IO.println s!"GRAMMAR|0|{renderTrace []}"
  for w in [1,2,64,1024] do
    let m := 2^w-1
    let rs : List Row := [⟨0,m,0⟩,⟨m,0,1⟩,⟨m,m,0⟩]
    IO.println s!"GRAMMAR|{w}|{renderTrace rs}"
#eval exportGrammar
#print axioms tail_roundtrip
#print axioms trace_roundtrip
#print axioms canonical_roundtrip
#print axioms canonical_sound
end QContractRestrictedJSON

import TraceBoundary
import Lean.Data.Json
namespace QContractResearch
open Lean

-- The program/claim identity is supplied by a trusted caller. We
-- deliberately do not implement SHA-256 or the full Python canonical
-- JSON protocol here. Reconstruct the exact Lean canonical string to
-- reject extra fields, duplicate keys and alternate encodings.
def rawMaskJson (r : RawMask) : Json := Json.arr #[toJson r.x,toJson r.z,toJson r.sign]

def readMaskJson (j : Json) : Except String RawMask := do
  let a ← j.getArr?
  if a.size != 3 then throw "mask arity"
  let x ← (a[0]!).getNat?
  let z ← (a[1]!).getNat?
  let s ← (a[2]!).getNat?
  pure ⟨x,z,s⟩

def payloadJson (digest : String) (claim : Json) (n : Nat) (rs : List RawMask) : Json :=
  Json.mkObj [("schema",toJson "qcontract.clifford-transition-evidence/v1"),
    ("program_digest",toJson digest),("claim",claim),("width",toJson n),
    ("verdict",toJson "PASS"),("trace",Json.arr (rs.map rawMaskJson).toArray)]

def parseTrace (raw digest : String) (claim : Json) (n : Nat) : Except String (List RawMask) := do
  let obj ← Json.parse raw
  let arr ← (← obj.getObjVal? "trace").getArr?
  let rs ← arr.toList.mapM readMaskJson
  if raw != (payloadJson digest claim n rs).compress then throw "identity or encoding"
  pure rs

def checkJsonTrace {n : Nat} (raw digest : String) (claim : Json)
    (steps : List (WideOp n)) (a goal : WidePauli n) (budget : Nat) : Bool :=
  if raw.utf8ByteSize > 8000000 || steps.length > 4096 then false
  else match parseTrace raw digest claim n with
    | .error _ => false
    | .ok rs => checkRawTrace steps a goal rs budget

theorem jsonTrace_sound {n : Nat} (raw digest : String) (claim : Json)
    (steps : List (WideOp n)) (a goal : WidePauli n) (budget : Nat)
    (h : checkJsonTrace raw digest claim steps a goal budget = true) :
    wideWalk steps a = goal ∧ steps.length ≤ budget := by
  unfold checkJsonTrace at h
  split at h
  · contradiction
  · cases hp : parseTrace raw digest claim n with
    | error e => simp [hp] at h
    | ok rs =>
      have hs : checkRawTrace steps a goal rs budget = true := by simpa [hp] using h
      have ht := rawTrace_sound steps a goal rs budget hs
      exact ⟨ht.1,ht.2.1 ▸ ht.2.2⟩

-- Execute the real Lean parser and check a typed two-wire transition.
-- ASCII claim fixture only; no claim of complete Python compatibility.
def jsonFixture : IO Unit := do
  let n := 2
  let ops : List (WideOp n) := [.one .h ⟨0,by decide⟩]
  let a := decodeMasks n 1 0 false
  let goal := wideWalk ops a
  let digest := "d9d8588c31619033238a1c363aad7977ade0976ac8bb99804ec0efa6997d166b"
  let claimText := "{\"after\":{\"sign\":0,\"width\":2,\"x\":1,\"z\":0},\"before\":{\"sign\":0,\"width\":2,\"x\":0,\"z\":1},\"domain\":\"transition\",\"name\":\"fixture\"}"
  let claim ← match Json.parse claimText with
    | .ok c => pure c
    | .error e => throw (IO.userError e)
  let rows : List RawMask := [⟨0,1,0⟩]
  -- Actual bytes from frozen Python wheel portable_clifford.produce.
  let raw := "{\"claim\":{\"after\":{\"sign\":0,\"width\":2,\"x\":1,\"z\":0},\"before\":{\"sign\":0,\"width\":2,\"x\":0,\"z\":1},\"domain\":\"transition\",\"name\":\"fixture\"},\"program_digest\":\"d9d8588c31619033238a1c363aad7977ade0976ac8bb99804ec0efa6997d166b\",\"schema\":\"qcontract.clifford-transition-evidence/v1\",\"trace\":[[0,1,0]],\"verdict\":\"PASS\",\"width\":2}"
  let ok := checkJsonTrace raw digest claim ops a goal 1
  let cases := [raw++" ",raw.replace "\"width\":2}" "\"width\":2,\"width\":2}",(payloadJson "wrong" claim n rows).compress,
    (payloadJson digest claim n [⟨0,1,1⟩]).compress,
    (payloadJson digest claim n []).compress,
    (payloadJson digest claim n [⟨4,1,0⟩]).compress]
  if !ok then throw (IO.userError "JSON valid fixture rejected")
  for bad in cases do
    if checkJsonTrace bad digest claim ops a goal 1 then
      throw (IO.userError "JSON invalid fixture accepted")
  if checkJsonTrace raw digest claim ops a goal 0 then
    throw (IO.userError "budget")
  IO.println s!"JSON_TRACE_FIXTURE,1,{cases.length+1}"
  IO.println s!"JSON_TRACE_RAW,{raw}"

#eval jsonFixture
#print axioms jsonTrace_sound
end QContractResearch

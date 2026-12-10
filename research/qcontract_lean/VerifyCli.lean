import JsonTrace
import VerdictBoundary
namespace QContractResearch
open Lean

-- Experimental independent consumer. The caller supplies the SHA256
-- of the exact program bytes; the stdlib launcher binds those bytes.
-- ASCII claim names only; no generic Unicode codec equivalence claim.
def need (b : Bool) (msg : String) : Except String Unit :=
  if b then .ok () else .error msg

def fieldNat (j : Json) (k : String) : Except String Nat := do
  (← j.getObjVal? k).getNat?

def fieldStr (j : Json) (k : String) : Except String String := do
  (← j.getObjVal? k).getStr?

def packedOfRaw (n : Nat) (r : RawMask) : Except String Packed := do
  need (admissibleMask n r) "mask"
  pure ⟨r.x,r.z,r.sign == 1⟩

def readObservable (n : Nat) (j : Json) : Except String Packed := do
  let w ← fieldNat j "width"
  need (w == n) "observable width"
  let x ← fieldNat j "x"
  let z ← fieldNat j "z"
  let s ← fieldNat j "sign"
  need (j.compress == (Json.mkObj [("width",toJson n),("x",toJson x),
    ("z",toJson z),("sign",toJson s)]).compress) "observable fields"
  packedOfRaw n ⟨x,z,s⟩

def readWire (n : Nat) (j : Json) : Except String (Fin n) := do
  let i ← j.getNat?
  if h : i < n then pure ⟨i,h⟩ else throw "wire"

def readOp (n : Nat) (j : Json) : Except String (WideOp n) := do
  let g ← fieldStr j "gate"
  let ws ← (← j.getObjVal? "wires").getArr?
  need (j.compress == (Json.mkObj [("gate",toJson g),("wires",Json.arr ws)]).compress) "op fields"
  if g == "cx" then
    need (ws.size == 2) "cx arity"
    let c ← readWire n ws[0]!
    let t ← readWire n ws[1]!
    if h : c ≠ t then pure (.cx ⟨c,t,h⟩) else throw "alias"
  else
    need (ws.size == 1) "single arity"
    let i ← readWire n ws[0]!
    let sg ← match g with
      | "h" => pure SingleGate.h
      | "s" => pure SingleGate.s
      | "sdg" => pure SingleGate.sdg
      | "x" => pure SingleGate.x
      | "z" => pure SingleGate.z
      | _ => throw "unsupported gate"
    pure (.one sg i)

def readProgram (raw : String) : Except String (Sigma fun n => List (WideOp n)) := do
  let p ← Json.parse raw
  let n ← fieldNat p "width"
  need (decide (0 < n ∧ n ≤ 1024)) "width"
  let ops ← (← p.getObjVal? "operations").getArr?
  need (ops.size ≤ 4096) "gate cap"
  let expected := Json.mkObj [("schema",toJson "qcontract.program/v1"),
    ("width",toJson n),("wire_order",toJson "little-endian"),("operations",Json.arr ops)]
  need (raw == expected.compress) "program encoding"
  let steps ← ops.toList.mapM (readOp n)
  pure ⟨n,steps.reverse⟩

def checkBoundedReplay {n : Nat} (ops : List (WideOp n)) (a claimed : Packed)
    (states : List Packed) (budget : Nat) (verdict : Bool) : Bool :=
  let terminal := states.getLastD a
  replayVerdict ops a claimed terminal states budget verdict

theorem boundedReplay_pass {n : Nat} (ops : List (WideOp n)) (a claimed : Packed)
    (states : List Packed) (budget : Nat)
    (h : checkBoundedReplay ops a claimed states budget true = true) :
    wideWalk ops (unpack a) = unpack claimed := by
  exact replayPass_sound ops a claimed (states.getLastD a) states budget h

theorem boundedReplay_fail {n : Nat} (ops : List (WideOp n)) (a claimed : Packed)
    (states : List Packed) (budget : Nat)
    (h : checkBoundedReplay ops a claimed states budget false = true) :
    packedWalk ops a ≠ claimed := by
  exact replayFail_packed_sound ops a claimed (states.getLastD a) states budget h

def verifyBytes (program claimRaw raw digest : String) (budget : Nat) : Except String String := do
  need (decide (program.utf8ByteSize ≤ 8000000 ∧ claimRaw.utf8ByteSize ≤ 8000000 ∧
    raw.utf8ByteSize ≤ 8000000 ∧ 1 ≤ budget ∧ budget ≤ 2000000)) "input cap"
  let ⟨n,ops⟩ ← readProgram program
  let claim ← Json.parse claimRaw
  let name ← fieldStr claim "name"
  need (decide (0 < name.length ∧ name.length ≤ 96) &&
    name.toList.all (fun c => decide (32 ≤ c.toNat ∧ c.toNat ≤ 126)) &&
    !name.startsWith " " && !name.endsWith " ") "claim name"
  let a ← readObservable n (← claim.getObjVal? "after")
  let b ← readObservable n (← claim.getObjVal? "before")
  let expectedClaim := Json.mkObj [("name",toJson name),("domain",toJson "transition"),
    ("after",← claim.getObjVal? "after"),("before",← claim.getObjVal? "before")]
  need (claimRaw == expectedClaim.compress) "claim encoding"
  let j ← Json.parse raw
  let v ← fieldStr j "verdict"
  need (v == "PASS" || v == "FAIL") "verdict"
  let arr ← (← j.getObjVal? "trace").getArr?
  need (arr.size == ops.length) "trace length"
  let rows ← arr.toList.mapM readMaskJson
  let expected := Json.mkObj [("schema",toJson "qcontract.clifford-transition-evidence/v1"),
    ("program_digest",toJson digest),("claim",expectedClaim),("width",toJson n),
    ("verdict",toJson v),("trace",Json.arr (rows.map rawMaskJson).toArray)]
  need (raw == expected.compress) "certificate identity or encoding"
  let states ← rows.mapM (packedOfRaw n)
  if ops.length > budget then pure "exhausted"
  else if checkBoundedReplay ops a b states budget (v == "PASS") then pure ("valid:" ++ v)
  else throw "trace or verdict"

-- E02 candidate: strict canonical decimal grammar over ASCII trace bytes.
-- The reference parser remains available and is the default. This parser
-- is empirically compared, not yet a proved concrete codec refinement.
def traceDigit (c : UInt8) : Bool := c >= 48 && c <= 57

def traceChar (bytes : ByteArray) (pos stop : Nat) (c : UInt8) : Except String Nat := do
  need (pos < stop && bytes[pos]! == c) "trace delimiter"
  pure (pos+1)

def traceNat (bytes : ByteArray) (start stop : Nat) : Except String (Nat × Nat) := do
  need (start < stop && traceDigit bytes[start]!) "trace digit"
  if bytes[start]! == 48 then
    need (start+1 >= stop || !traceDigit bytes[start+1]!) "leading zero"
    return (0,start+1)
  let mut pos := start
  let mut acc : Nat := 0
  let mut chunk : Nat := 0
  let mut count : Nat := 0
  -- 309 decimal digits suffice for any admitted 1024-bit mask.
  for _ in List.range 309 do
    if pos >= stop || !traceDigit bytes[pos]! then break
    chunk := chunk*10 + (bytes[pos]!.toNat-48)
    count := count+1
    pos := pos+1
    if count == 9 then
      acc := acc*1000000000+chunk
      chunk := 0
      count := 0
  need (pos >= stop || !traceDigit bytes[pos]!) "trace integer cap"
  pure (acc*10^count+chunk,pos)

def traceRowsFast (n : Nat) (bytes : ByteArray) (start stop count : Nat) :
    Except String (List Packed) := do
  let mut pos := start
  let mut rows : List Packed := []
  for k in List.range count do
    if k != 0 then pos ← traceChar bytes pos stop 44
    pos ← traceChar bytes pos stop 91
    let (x,p) ← traceNat bytes pos stop
    pos ← traceChar bytes p stop 44
    let (z,p) ← traceNat bytes pos stop
    pos ← traceChar bytes p stop 44
    let (s,p) ← traceNat bytes pos stop
    pos ← traceChar bytes p stop 93
    let state ← packedOfRaw n ⟨x,z,s⟩
    rows := state :: rows
  need (pos == stop) "trace length or trailing bytes"
  pure rows.reverse

def fastCertificatePrefix (digest : String) (claim : Json) : String :=
  ((Json.mkObj [("schema",toJson "qcontract.clifford-transition-evidence/v1"),
    ("program_digest",toJson digest),("claim",claim)]).compress.dropEnd 1).copy ++ ",\"trace\":["

def fastCertificateSuffix (n : Nat) (verdict : String) : String :=
  "]," ++ ((Json.mkObj [("verdict",toJson verdict),("width",toJson n)]).compress.drop 1).copy

def verifyBytesFast (program claimRaw raw digest : String) (budget : Nat) : Except String String := do
  need (decide (program.utf8ByteSize ≤ 8000000 ∧ claimRaw.utf8ByteSize ≤ 8000000 ∧
    raw.utf8ByteSize ≤ 8000000 ∧ 1 ≤ budget ∧ budget ≤ 2000000)) "input cap"
  let ⟨n,ops⟩ ← readProgram program
  let claim ← Json.parse claimRaw
  let name ← fieldStr claim "name"
  need (decide (0 < name.length ∧ name.length ≤ 96) &&
    name.toList.all (fun c => decide (32 ≤ c.toNat ∧ c.toNat ≤ 126)) &&
    !name.startsWith " " && !name.endsWith " ") "claim name"
  let a ← readObservable n (← claim.getObjVal? "after")
  let b ← readObservable n (← claim.getObjVal? "before")
  let expectedClaim := Json.mkObj [("name",toJson name),("domain",toJson "transition"),
    ("after",← claim.getObjVal? "after"),("before",← claim.getObjVal? "before")]
  need (claimRaw == expectedClaim.compress) "claim encoding"
  let head := fastCertificatePrefix digest expectedClaim
  let passTail := fastCertificateSuffix n "PASS"
  let failTail := fastCertificateSuffix n "FAIL"
  let (v,tail) ← if raw.endsWith passTail then pure ("PASS",passTail)
    else if raw.endsWith failTail then pure ("FAIL",failTail)
    else throw "certificate verdict or suffix"
  need (raw.startsWith head && head.utf8ByteSize+tail.utf8ByteSize <= raw.utf8ByteSize)
    "certificate identity or encoding"
  let states ← traceRowsFast n raw.toUTF8 head.utf8ByteSize
    (raw.utf8ByteSize-tail.utf8ByteSize) ops.length
  if ops.length > budget then pure "exhausted"
  else if checkBoundedReplay ops a b states budget (v == "PASS") then pure ("valid:" ++ v)
  else throw "trace or verdict"

def verifyRequest (line : String) : Except String String := do
  let j ← Json.parse line
  verifyBytes (← fieldStr j "program") (← fieldStr j "claim")
    (← fieldStr j "certificate") (← fieldStr j "digest") (← fieldNat j "budget")

def cli : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    let result := if line.utf8ByteSize > 50000000 then "invalid"
      else match verifyRequest line with
      | .ok v => v
      | .error _ => "invalid"
    output.putStrLn result
    output.flush

-- E02: alternative INTERNAL transport, five LF-terminated ASCII fields.
-- Caller still computes digest from exact program bytes. No parser or
-- mathematical check in verifyBytes is changed. A partial frame closes
-- the session; never resynchronize an untrusted partial message.
def frameField (input : IO.FS.Stream) : IO (Option String) := do
  let line ← input.getLine
  if line.isEmpty || !line.endsWith "\n" then return none
  return some (line.dropEnd 1).copy

-- E02 adaptive candidate: a size-only performance heuristic, never an
-- admission decision. Freeze thresholds before held-out evaluation.
def preferFastTrace (program raw : String) : Bool :=
  decide (8192 ≤ raw.utf8ByteSize ∧ 3*program.utf8ByteSize ≤ raw.utf8ByteSize)

def cliFramed (fast : Bool := false) (adaptive : Bool := false) : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let some budgetText ← frameField input | break
    let some digest ← frameField input | break
    let some program ← frameField input | break
    let some claim ← frameField input | break
    let some raw ← frameField input | break
    let result := match budgetText.toSlice.toNat? with
      | none => "invalid"
      | some budget =>
        match (if fast || (adaptive && preferFastTrace program raw) then verifyBytesFast program claim raw digest budget else verifyBytes program claim raw digest budget) with
        | .ok v => v
        | .error _ => "invalid"
    output.putStrLn result
    output.flush

-- E02 diagnostic only. Does not change verifyBytes or its admission rules.
-- Use a separately prepared admitted request, and check reference agreement.
def profileLift (r : Except String α) : IO α :=
  match r with
  | .ok a => pure a
  | .error e => throw (IO.userError e)

def profileOne (program claimRaw raw digest : String) (budget : Nat) : IO Unit := do
  let ⟨n,ops⟩ ← profileLift (readProgram program)
  let claim ← profileLift (Json.parse claimRaw)
  let a ← profileLift (readObservable n (← profileLift (claim.getObjVal? "after")))
  let b ← profileLift (readObservable n (← profileLift (claim.getObjVal? "before")))
  let start ← IO.monoNanosNow
  let j ← profileLift (Json.parse raw)
  let parsed ← IO.monoNanosNow
  let v ← profileLift (fieldStr j "verdict")
  let traceJson ← profileLift (j.getObjVal? "trace")
  let arr ← profileLift traceJson.getArr?
  let rows ← profileLift (arr.toList.mapM readMaskJson)
  let extracted ← IO.monoNanosNow
  let expected := Json.mkObj [("schema",toJson "qcontract.clifford-transition-evidence/v1"),
    ("program_digest",toJson digest),("claim",claim),("width",toJson n),
    ("verdict",toJson v),("trace",Json.arr (rows.map rawMaskJson).toArray)]
  if raw != expected.compress then throw (IO.userError "profile canonicality")
  let canonical ← IO.monoNanosNow
  let states ← profileLift (rows.mapM (packedOfRaw n))
  let admitted ← IO.monoNanosNow
  if !checkBoundedReplay ops a b states budget (v == "PASS") then
    throw (IO.userError "profile replay")
  let replayed ← IO.monoNanosNow
  let result ← profileLift (verifyBytes program claimRaw raw digest budget)
  if result != "valid:" ++ v then throw (IO.userError "profile reference mismatch")
  let finished ← IO.monoNanosNow
  IO.println s!"PROFILE_NS,{n},{ops.length},{raw.utf8ByteSize},{parsed-start},{extracted-parsed},{canonical-extracted},{admitted-canonical},{replayed-admitted},{finished-replayed}"

def cliProfile : IO Unit := do
  let input ← IO.getStdin
  repeat
    let some budgetText ← frameField input | break
    let some digest ← frameField input | break
    let some program ← frameField input | break
    let some claim ← frameField input | break
    let some raw ← frameField input | break
    let some budget := budgetText.toSlice.toNat? | throw (IO.userError "budget")
    profileOne program claim raw digest budget

#print axioms boundedReplay_pass
#print axioms boundedReplay_fail
end QContractResearch

def main (args : List String) : IO Unit :=
  if args == ["--framed"] then QContractResearch.cliFramed
  else if args == ["--framed-fast"] then QContractResearch.cliFramed true
  else if args == ["--framed-adaptive"] then QContractResearch.cliFramed false true
  else if args == ["--profile"] then QContractResearch.cliProfile
  else QContractResearch.cli

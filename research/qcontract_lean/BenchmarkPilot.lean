import WideCertificate
namespace QContractResearch

-- Diagnostic timing of typed certificate checking only. No compilation,
-- export, producer, serialization or dedicated-host claim.
def benchWidth (n : Nat) (h : 0 < n) : IO Unit := do
  let gs := wideFixtureOps n h
  let a := decodeMasks n (2^(n-1)) (2^(n-1)) true
  let goal := wideWalk gs a
  let trace := wideTrace gs a
  for iteration in List.range 3 do
    let start ← IO.monoNanosNow
    let ok := checkWideCertificate gs a goal trace gs.length
    if !ok then throw (IO.userError "certificate failed")
    let elapsed := (← IO.monoNanosNow) - start
    IO.println s!"LEAN_CHECK_NS,{n},{gs.length},{iteration},{elapsed}"

#eval benchWidth 8 (by decide)
#eval benchWidth 64 (by decide)
#eval benchWidth 128 (by decide)
#eval benchWidth 1024 (by decide)
end QContractResearch

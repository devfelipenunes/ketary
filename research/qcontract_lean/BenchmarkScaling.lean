import WideCertificate
namespace QContractResearch

-- Bounded shared-runner scaling diagnostic. Warm up each input, then
-- collect raw observations, without claiming a production speed ratio.
def benchScaling (n : Nat) (h : 0 < n) : IO Unit := do
  for copies in [1,2,4] do
    let gs := (List.replicate copies (wideFixtureOps n h)).flatten
    let a := decodeMasks n (2^(n-1)) (2^(n-1)) true
    let goal := wideWalk gs a
    let trace := wideTrace gs a
    if !checkWideCertificate gs a goal trace gs.length then throw (IO.userError "warmup")
    for iteration in List.range 5 do
      let start ← IO.monoNanosNow
      let ok := checkWideCertificate gs a goal trace gs.length
      if !ok then throw (IO.userError "valid trace rejected")
      let elapsed := (← IO.monoNanosNow) - start
      IO.println s!"SCALING_NS,{n},{gs.length},{iteration},{elapsed}"

#eval benchScaling 8 (by decide)
#eval benchScaling 64 (by decide)
#eval benchScaling 1024 (by decide)
end QContractResearch

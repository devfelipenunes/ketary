import PackedCertificate
namespace QContractResearch

-- Long trace diagnostic of the compact Lean checker only.
-- Gate counts <= 4096, constructed before timing, no parser cost.
def benchLongPacked (n : Nat) (h : 0 < n) : IO Unit := do
  for copies in [32,128,512] do
    let ops := (List.replicate copies (wideFixtureOps n h)).flatten
    let a : Packed := ⟨2^(n-1),2^(n-1),true⟩
    let goal := packedWalk ops a
    let trace := packedTrace ops a
    let bad := {goal with negative := !goal.negative}
    if ops.length > 4096 || !checkPackedCertificate ops a goal trace ops.length ||
        checkPackedCertificate ops a bad trace ops.length ||
        checkPackedCertificate ops a goal trace (ops.length-1) then
      throw (IO.userError "long trace control failed")
    for iteration in List.range 5 do
      let start ← IO.monoNanosNow
      let ok := checkPackedCertificate ops a goal trace ops.length
      if !ok then throw (IO.userError "long trace rejected")
      let elapsed := (← IO.monoNanosNow) - start
      IO.println s!"LONG_PACKED_NS,{n},{ops.length},{iteration},{elapsed}"

set_option maxRecDepth 100000 in
#eval benchLongPacked 64 (by decide)
set_option maxRecDepth 100000 in
#eval benchLongPacked 1024 (by decide)
end QContractResearch

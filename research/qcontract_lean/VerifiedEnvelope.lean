import Bounds
import WideGenerator
namespace QContractVerifiedEnvelope
open QContractWideModel QContractIntegrated QContractRefinement QContractBounds QContractWideGenerator
-- A successful typed envelope yields the same result through the generator model.
theorem accepted_generator {n : Nat} {K : Type} [DecidableEq K] (expected : K)
    (gs : List (Op n)) (a : Mask) (e : Envelope K)
    (h : checkEnvelope expected gs a e = true) :
    e.key = expected ∧ e.trace.length = gs.length ∧ maskValid e.goal ∧
    e.goal = toRaw n (maskRun gs a) ∧
    genRun gs (maskView n a) = some (maskView n (maskRun gs a)) := by
  have hh := envelope_sound expected gs a e h
  exact ⟨hh.1,hh.2.1,hh.2.2.2.1,hh.2.2.1,
    (gen_run_refines gs (maskView n a)).trans (congrArg some hh.2.2.2.2.symm)⟩
theorem accepted_bounded_trace {n : Nat} {K : Type} [DecidableEq K] (expected : K)
    (gs : List (Op n)) (a : Mask) (e : Envelope K)
    (lo : 1 ≤ n) (hi : n ≤ 1024) (hb : bounded n a)
    (h : checkEnvelope expected gs a e = true) :
    ∀ row ∈ e.trace, row.width = n ∧ maskValid row := by
  have hh : e.schema = 1 ∧ e.key = expected ∧ gs.length ≤ 4096 ∧
    maskValid (toRaw n a) ∧ maskValid e.goal ∧
    rowsValid n e.trace = true ∧ e.trace = maskTrace gs a ∧ e.goal = toRaw n (maskRun gs a) := by
    simpa [checkEnvelope] using h
  rw [hh.2.2.2.2.2.2.1]
  exact trace_bounded gs a lo hi hb
#print axioms accepted_generator
#print axioms accepted_bounded_trace
end QContractVerifiedEnvelope

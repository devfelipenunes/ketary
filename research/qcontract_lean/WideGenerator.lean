import Integrated
import GeneratorReplay
namespace QContractWideGenerator
open QContractWideModel QContractIntegrated QContractResearch QContractGeneratorReplay
def localInput {n : Nat} (a : Wide n) (i : Fin n) : Signed :=
  ⟨a.x i,false,a.z i,false,a.neg⟩
def liftUnary {n : Nat} (a : Wide n) (i : Fin n) (b : Signed) : Wide n :=
  ⟨writeBit a.x i b.xc,writeBit a.z i b.zc,b.negative⟩
def liftCX {n : Nat} (a : Wide n) (c t : Fin n) (b : Signed) : Wide n :=
  ⟨writeBit a.x t b.xt,writeBit a.z c b.zc,b.negative⟩
def unary {n : Nat} (g : Gate) (a : Wide n) (i : Fin n) : Option (Wide n) :=
  (generatorStep g (localInput a i)).map (liftUnary a i)
def genStep {n : Nat} (op : Op n) (a : Wide n) : Option (Wide n) :=
  match op with
  | .h i => unary .h a i
  | .s i => unary .s a i
  | .sdg i => unary .sdg a i
  | .x i => unary .x a i
  | .z i => unary .z a i
  | .cx c t _ => (generatorStep .cx (QContractConnected.project a c t)).map (liftCX a c t)
theorem write_same {n : Nat} (f : Fin n → Bool) (i : Fin n) : writeBit f i (f i) = f := by
  funext j
  by_cases h : j = i
  · subst j; simp [writeBit]
  · simp [writeBit,h]
theorem gen_step_refines {n : Nat} (op : Op n) (a : Wide n) :
    genStep op a = some (wideStep op a) := by
  cases op <;> simp [genStep,unary,generator_agrees,localInput,liftUnary,liftCX,
    wideStep,propagate,hGate,cxGate,wideS,wideX,wideZ,QContractConnected.project,write_same]
def genRun {n : Nat} : List (Op n) → Wide n → Option (Wide n)
  | [], a => some a
  | g :: gs, a => (genStep g a).bind (genRun gs)
theorem gen_run_refines {n : Nat} (gs : List (Op n)) (a : Wide n) :
    genRun gs a = some (wideRun gs a) := by
  induction gs generalizing a with
  | nil => rfl
  | cons g gs ih =>
    simp [genRun,wideRun,gen_step_refines,ih]
-- Relational replay with generator steps, independent local multiplication and arbitrary wire embedding.
inductive GenTrace {n : Nat} : List (Op n) → Wide n → List (Wide n) → Wide n → Prop where
  | nil (a : Wide n) : GenTrace [] a [] a
  | cons (g : Op n) (gs : List (Op n)) (a b : Wide n) (tr : List (Wide n)) (goal : Wide n)
      (step : genStep g a = some b) (tail : GenTrace gs b tr goal) :
      GenTrace (g :: gs) a (b :: tr) goal
theorem gen_trace_sound {n : Nat} {gs : List (Op n)} {a : Wide n} {tr : List (Wide n)}
    {goal : Wide n} (h : GenTrace gs a tr goal) : wideRun gs a = goal := by
  induction h with
  | nil a => rfl
  | cons g gs a b tr goal step tail ih =>
    rw [gen_step_refines] at step
    have hb := Option.some.inj step
    simpa [wideRun,hb] using ih
#print axioms write_same
#print axioms gen_step_refines
#print axioms gen_run_refines
#print axioms gen_trace_sound
end QContractWideGenerator

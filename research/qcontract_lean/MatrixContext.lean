import Connected
namespace QContractMatrixContext
open QContractExactLocal QContractConnected
-- Pointwise local tensor factor times an arbitrary spectator factor.
-- H is unnormalized; its factor of two is explicit.
theorem h_context (x z n r c : Bool) (spectator : G) :
    gm (entry (conj had (pauli x z n)) r c) spectator =
    gm (entry (scale ⟨2,0⟩ (pauli z x (Bool.xor n (x && z)))) r c) spectator := by
  rw [exact_hadamard]
theorem s_context (x z n r c : Bool) (spectator : G) :
    gm (entry (conj phase (pauli x z n)) r c) spectator =
    gm (entry (pauli x (Bool.xor z x) (Bool.xor n (x && !z))) r c) spectator := by
  rw [exact_phase]
theorem sdg_context (x z n r c : Bool) (spectator : G) :
    gm (entry (conj (adj phase) (pauli x z n)) r c) spectator =
    gm (entry (pauli x (Bool.xor z x) (Bool.xor n (x && z))) r c) spectator := by
  rw [exact_inverse_phase]
theorem x_context (x z n r c : Bool) (spectator : G) :
    gm (entry (conj px (pauli x z n)) r c) spectator =
    gm (entry (pauli x z (Bool.xor n z)) r c) spectator := by
  rw [exact_x]
theorem z_context (x z n r c : Bool) (spectator : G) :
    gm (entry (conj pz (pauli x z n)) r c) spectator =
    gm (entry (pauli x z (Bool.xor n x)) r c) spectator := by
  rw [exact_z]
#print axioms h_context
#print axioms s_context
#print axioms sdg_context
#print axioms x_context
#print axioms z_context
end QContractMatrixContext

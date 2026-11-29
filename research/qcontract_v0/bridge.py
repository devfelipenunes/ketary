"""Experimental bridge from independent Python models to the installed exact engine.

No circuit conversion through Qiskit. Private Alpha imports are intentional
during migration; not a stable public interface.
"""
from .models import ProgramIR
from .contracts import ContractIR

CODES = {"h":0, "s":1, "sdg":2, "x":3, "z":4, "cx":5, "t":6, "tdg":7}


def pack(program):
    if type(program) is not ProgramIR:
        raise TypeError("ProgramIR required")
    if program.width > 64:
        raise ValueError("current exact packed verifier supports at most 64 wires")
    return bytes(v for op in program.operations
                 for v in (CODES[op.gate], op.wires[0],
                           op.wires[1] if op.gate == "cx" else 0))


def prepare_program(program, **policy_options):
    from qcontract import Prepared
    from qcontract._core.native9 import RustSession
    from qcontract._core.candidate28 import Policy
    from qcontract._core.qualified31 import Engine
    payload = pack(program)
    options = {"state_fallback": True, **policy_options}
    policy = Policy(**options)
    policy.validate()
    return Prepared(Engine.prepare(RustSession(program.width, payload), policy))


def verify_program(program, contract, *, max_work=2_000_000, **policy_options):
    from qcontract import Plan, Named, Transition, StateEigen
    if type(program) is not ProgramIR or type(contract) is not ContractIR:
        raise TypeError("typed program and contract required")
    if program.width != contract.width:
        raise ValueError("program/contract width mismatch")
    named = []
    for claim in contract.claims:
        before, after = claim.legacy_masks(program.width)
        spec = Transition(before, after) if claim.domain == "transition" else StateEigen(after)
        named.append(Named(claim.name, spec))
    return Plan(tuple(named)).verify(prepare_program(program, **policy_options), max_work=max_work)

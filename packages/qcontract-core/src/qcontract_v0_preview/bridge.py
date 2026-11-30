"""Experimental bridge from independent Python models to the installed exact engine.

No circuit conversion through Qiskit. Private Alpha imports are intentional
during migration; not a stable public interface.
"""
from .models import ProgramIR
from .contracts import ContractIR, Claim
from . import domains as d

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


def lower_claim(claim, width, references, prepared, policy_options):
    import qcontract as q
    if type(claim) is Claim:
        before,after=claim.legacy_masks(width)
        return q.Transition(before,after) if claim.domain=="transition" else q.StateEigen(after)
    if type(claim) is not d.NamedDomain:
        raise TypeError("typed claim")
    claim.validate(width)
    s=claim.specification
    t=type(s)
    def mask(o):
        return o.mask_for(width)
    if t in (d.Equivalent,d.RelativeAction):
        key=s.reference.program_digest
        reference=references.get(key)
        if type(reference) is not ProgramIR or reference.width!=width or reference.digest!=key:
            raise ValueError("missing or mismatched reference program")
        if key not in prepared:
            prepared[key]=prepare_program(reference,**policy_options)
        ref=prepared[key]
    if t is d.CleanInput:
        return q.CleanInput(s.ancillas)
    if t is d.RelativeAction:
        # Public Prepared helper binds the native snapshot.
        return ref.action_matches(ref,ancillas=s.ancillas)
    if t is d.Equivalent:
        return ref.equivalent_to(ref,strict=s.strict)
    if t is d.Separable:
        return q.Separable(s.cut)
    if t is d.ZBranch:
        def coeff(v):
            return ((v.a,v.b),v.exponent)
        return q.ZBranch(s.wire,s.outcome,mask(s.observable),coeff(s.probability),coeff(s.expectation))
    if t is d.SumTransition:
        return q.SumTransition(tuple((mask(o),v) for o,v in s.pre),tuple((mask(o),v) for o,v in s.post))
    if t is d.NoiseAfter:
        return q.NoiseAfter(mask(s.pre),mask(s.post),tuple((mask(o),w) for o,w in s.entries),s.denominator,s.coefficient)
    if t is d.Correctable:
        return q.Correctable(tuple(map(mask,s.stabilizers)),tuple(map(mask,s.errors)))
    raise TypeError("unsupported contract domain")


def preparation_inventory(program, contract, *, references=None, max_preparation_operations=200_000):
    """Structural admission, not a measured CPU/RSS/native kernel work limit."""
    if type(program) is not ProgramIR or type(contract) is not ContractIR:
        raise TypeError("typed program and contract required")
    if program.width != contract.width:
        raise ValueError("program/contract width mismatch")
    if program.width > 64:
        raise ValueError("native width cap")
    if type(max_preparation_operations) is not int or not 0 <= max_preparation_operations <= 200_000:
        raise ValueError("preparation operation cap")
    if references is None:
        references = {}
    if type(references) is not dict or len(references) > 64:
        raise ValueError("bounded reference dictionary")
    required = {c.specification.reference.program_digest for c in contract.claims
                if type(c) is d.NamedDomain and type(c.specification) in (d.Equivalent, d.RelativeAction)}
    total = 0
    for key in sorted(required):
        r = references.get(key)
        if type(r) is not ProgramIR or r.width != program.width or r.digest != key:
            raise ValueError("missing or mismatched reference program")
        total += len(r.operations)
        if total > 100_000:
            raise ValueError("reference operation cap")
    source = len(program.operations)
    if source + total > max_preparation_operations:
        raise ValueError("combined preparation operation cap")
    return {"source_operations": source, "reference_operations": total,
            "distinct_references": len(required), "combined_operations": source + total,
            "operation_cap": max_preparation_operations}


def verify_program(program, contract, *, max_work=2_000_000, references=None,
                   max_preparation_operations=200_000, **policy_options):
    if type(max_work) is not int or not 1 <= max_work <= 2_000_000:
        raise ValueError("logical work cap")
    preparation_inventory(program, contract, references=references,
                          max_preparation_operations=max_preparation_operations)
    # No native import, reference preparation or FFI before admission.
    from qcontract import Plan, Named
    if references is None:
        references = {}
    prepared = {}
    named = tuple(Named(c.name, lower_claim(c, program.width, references, prepared, policy_options))
                  for c in contract.claims)
    return Plan(named).verify(prepare_program(program, **policy_options), max_work=max_work)

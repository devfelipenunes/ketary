"""Opt-in experimental binary Clifford Transition evidence.

Fixed-width little-endian masks, exact canonical metadata and independent
full replay. QCBD version 1 is experimental, not a stable interchange
promise. The existing JSON format and all default APIs are unchanged.
"""
import struct
from .models import Observable, canonical
from .portable_clifford import (
    MAX_BYTES, MAX_TRACE, Replay, identity, independent_step, validate_inputs,
)
from .wide_clifford import admit, step

MAGIC = b"QCBD\x01"
_HEADER = struct.Struct(">II")

def produce_binary(program, claim, *, max_work=2_000_000):
    """Produce an experimental certificate or None for unsupported/budget."""
    validate_inputs(program, claim, max_work)
    count = len(program.operations)
    if count > MAX_TRACE or count > max_work or not admit(program, claim.after, max_work):
        return None
    ident = identity(program, claim)
    meta = canonical({**ident, "verdict": "PASS"})
    size = (program.width + 7) // 8
    stride = 2 * size + 1
    start = len(MAGIC) + _HEADER.size + len(meta)
    total = start + stride * count
    if total > MAX_BYTES:
        raise ValueError("certificate size")
    blob = bytearray(total)
    blob[:len(MAGIC)] = MAGIC
    _HEADER.pack_into(blob, len(MAGIC), len(meta), count)
    pos = start
    current = claim.after.mask_for(program.width)
    for op in reversed(program.operations):
        current = step(current, op)
        x, z, sign = current
        blob[pos:pos+size] = x.to_bytes(size, "little")
        blob[pos+size:pos+2*size] = z.to_bytes(size, "little")
        blob[pos+2*size] = sign
        pos += stride
    if Observable(program.width, *current) != claim.before:
        meta = canonical({**ident, "verdict": "FAIL"})
    if len(meta) != start - len(MAGIC) - _HEADER.size:
        raise ArithmeticError("metadata size")
    blob[len(MAGIC)+_HEADER.size:start] = meta
    return bytes(blob)

def replay_binary(program, claim, blob, *, max_work=2_000_000):
    """Independently replay every admitted gate; no JSON fallback."""
    validate_inputs(program, claim, max_work)
    invalid = Replay("invalid")
    if type(blob) is not bytes or not len(MAGIC)+_HEADER.size <= len(blob) <= MAX_BYTES:
        return invalid
    if len(program.operations) > MAX_TRACE or any(o.gate in ("t", "tdg") for o in program.operations):
        return Replay("unavailable")
    if not blob.startswith(MAGIC):
        return invalid
    ml, count = _HEADER.unpack_from(blob, len(MAGIC))
    start = len(MAGIC) + _HEADER.size
    size = (program.width + 7) // 8
    stride = 2 * size + 1
    if count != len(program.operations) or ml == 0 or start+ml+stride*count != len(blob):
        return invalid
    ident = identity(program, claim)
    meta = blob[start:start+ml]
    if meta == canonical({**ident, "verdict": "PASS"}):
        verdict = "PASS"
    elif meta == canonical({**ident, "verdict": "FAIL"}):
        verdict = "FAIL"
    else:
        return invalid
    if count > max_work:
        return Replay("exhausted")
    view = memoryview(blob)
    current = claim.after
    pos = start + ml
    checked = 0
    for op in reversed(program.operations):
        x = int.from_bytes(view[pos:pos+size], "little")
        z = int.from_bytes(view[pos+size:pos+2*size], "little")
        s = view[pos+2*size]
        pos += stride
        if max(x, z).bit_length() > program.width or s > 1:
            return invalid
        got = Observable(program.width, x, z, s)
        if independent_step(current, op) != got:
            return Replay("invalid", checked_steps=checked)
        current = got
        checked += 1
    if ("PASS" if current == claim.before else "FAIL") != verdict:
        return Replay("invalid", checked_steps=checked)
    return Replay("valid", verdict, checked)

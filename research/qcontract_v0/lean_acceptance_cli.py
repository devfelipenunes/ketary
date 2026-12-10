"""Opt-in, Linux candidate acceptance CLI; no QContract producer import."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import os
import selectors
import time

INTERFACE = "qcontract-independent-verifier/v1"
MAX_BYTES = 8_000_000
MAX_OUTPUT = 64
VERDICTS = {b"valid:PASS\n": 0, b"valid:FAIL\n": 1, b"invalid\n": 2, b"exhausted\n": 2}

def bounded(path):
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("input byte limit")
    return data

def checked_exchange(binary, row, timeout):
    """Bound both output streams, write and read concurrently; Linux pipes only."""
    deadline = time.monotonic() + timeout
    with subprocess.Popen([str(binary)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, start_new_session=True, bufsize=0) as child:
        completed = False
        try:
            with selectors.DefaultSelector() as sel:
                pending = memoryview(row)
                out = bytearray()
                for stream, event, name in ((child.stdin, selectors.EVENT_WRITE, "in"),
                                            (child.stdout, selectors.EVENT_READ, "out"),
                                            (child.stderr, selectors.EVENT_READ, "err")):
                    os.set_blocking(stream.fileno(), False)
                    sel.register(stream, event, name)
                while sel.get_map():
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise TimeoutError("checker timeout")
                    events = sel.select(remaining)
                    if not events:
                        raise TimeoutError("checker timeout")
                    for key, _ in events:
                        stream, name = key.fileobj, key.data
                        try:
                            if name == "in":
                                n = os.write(stream.fileno(), pending[:65536])
                                if not n:
                                    raise RuntimeError("checker input closed")
                                pending = pending[n:]
                                if not pending:
                                    sel.unregister(stream)
                                    stream.close()
                            else:
                                chunk = os.read(stream.fileno(), MAX_OUTPUT + 1)
                                if not chunk:
                                    sel.unregister(stream)
                                    stream.close()
                                elif name == "err":
                                    raise RuntimeError("unexpected checker stderr")
                                else:
                                    out.extend(chunk)
                                    if len(out) > MAX_OUTPUT:
                                        raise RuntimeError("checker output cap")
                        except BlockingIOError:
                            continue
                code = child.wait(timeout=max(0, deadline - time.monotonic()))
                if code != 0 or pending or bytes(out) not in VERDICTS:
                    raise RuntimeError("unexpected checker protocol")
                completed = True
                return bytes(out)
        finally:
            # Kill the process group on every incomplete exchange, including a
            # child that exited while a descendant kept its pipes open.
            if not completed:
                import signal
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            child.wait()

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=INTERFACE)
    parser.add_argument("--binary", required=True, type=Path)
    parser.add_argument("--expected-binary-sha256", required=True)
    parser.add_argument("--budget", type=int, default=2_000_000)
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("program", type=Path)
    parser.add_argument("claim", type=Path)
    parser.add_argument("certificate", type=Path)
    args = parser.parse_args(argv)
    try:
        if sys.platform != "linux":
            raise ValueError("Linux verifier profile only")
        if not 1 <= args.budget <= 2_000_000 or not 1 <= args.timeout <= 180:
            raise ValueError("budget or timeout outside supported limits")
        binary = args.binary.resolve(strict=True)
        expected = args.expected_binary_sha256
        if len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
            raise ValueError("invalid expected checker digest")
        with binary.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != expected:
            raise ValueError("checker digest mismatch")
        program, claim, evidence = (bounded(p) for p in (args.program, args.claim, args.certificate))
        row = json.dumps({"program": program.decode("ascii"), "claim": claim.decode("ascii"),
                          "certificate": evidence.decode("ascii"),
                          "digest": hashlib.sha256(program).hexdigest(), "budget": args.budget},
                         ensure_ascii=True, separators=(",", ":")).encode("ascii") + b"\n"
        result = checked_exchange(binary, row, args.timeout)
        sys.stdout.write(result.decode("ascii"))
        return VERDICTS[result]
    except (OSError, ValueError, UnicodeError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"verification unavailable: {type(exc).__name__}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())

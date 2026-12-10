"""Opt-in, Linux candidate acceptance CLI; no QContract producer import."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

MAX_BYTES = 8_000_000
VERDICTS = {b"valid:PASS\n": 0, b"valid:FAIL\n": 1, b"invalid\n": 2, b"exhausted\n": 2}

def bounded(path):
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("input byte limit")
    return data

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", required=True, type=Path)
    parser.add_argument("--budget", type=int, default=2_000_000)
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("program", type=Path)
    parser.add_argument("claim", type=Path)
    parser.add_argument("certificate", type=Path)
    args = parser.parse_args(argv)
    try:
        if not 1 <= args.budget <= 2_000_000 or not 1 <= args.timeout <= 180:
            raise ValueError("budget or timeout outside supported limits")
        binary = args.binary.resolve(strict=True)
        program, claim, evidence = (bounded(p) for p in (args.program, args.claim, args.certificate))
        row = json.dumps({"program": program.decode("ascii"), "claim": claim.decode("ascii"),
                          "certificate": evidence.decode("ascii"),
                          "digest": hashlib.sha256(program).hexdigest(), "budget": args.budget},
                         ensure_ascii=True, separators=(",", ":")).encode("ascii") + b"\n"
        result = subprocess.run([str(binary)], input=row, capture_output=True,
                                timeout=args.timeout, check=True)
        if result.stdout not in VERDICTS or result.stderr:
            raise RuntimeError("unexpected checker protocol")
        sys.stdout.write(result.stdout.decode("ascii"))
        return VERDICTS[result.stdout]
    except (OSError, ValueError, UnicodeError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"verification unavailable: {type(exc).__name__}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())

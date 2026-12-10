"""Current-wheel producer, isolated checker CLI acceptance controls."""
import os
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
from qcontract.models import Observable, Operation, ProgramIR, canonical
from qcontract.contracts import Claim
from qcontract.portable_clifford import produce

def main():
    binary = Path(os.environ["QCONTRACT_LEAN_BINARY"]).resolve(strict=True)
    launcher = Path(__file__).with_name("lean_acceptance_cli.py").resolve()
    digest = hashlib.sha256(binary.read_bytes()).hexdigest()
    version = subprocess.run([sys.executable, "-I", str(launcher), "--version"], capture_output=True, check=True)
    assert version.stdout == b"qcontract-independent-verifier/v1\n", version
    p = ProgramIR(1, (Operation("h", (0,)), Operation("h", (0,))))
    a = Observable(1, 1, 0)
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        paths = [d / name for name in ("program.json", "claim.json", "certificate.json")]
        paths[0].write_bytes(p.to_json())
        for sign, verdict, code in ((0, b"valid:PASS\n", 0), (1, b"valid:FAIL\n", 1)):
            c = Claim("cli", "transition", a, Observable(1, 1, 0, sign))
            raw = produce(p, c)
            assert raw is not None
            paths[1].write_bytes(canonical(c.to_data()))
            paths[2].write_bytes(raw)
            cmd = [sys.executable, "-I", str(launcher), "--binary", str(binary), "--expected-binary-sha256", digest, *map(str, paths)]
            got = subprocess.run(cmd, capture_output=True, timeout=45)
            assert (got.returncode, got.stdout) == (code, verdict), got
            if sign == 0:
                got = subprocess.run(cmd + ["--budget", "1"], capture_output=True, timeout=45)
                assert (got.returncode, got.stdout) == (2, b"exhausted\n"), got
                paths[2].write_bytes(raw + b" ")
                got = subprocess.run(cmd, capture_output=True, timeout=45)
                assert (got.returncode, got.stdout) == (2, b"invalid\n"), got
                wrong_digest = cmd.copy()
                wrong_digest[6] = "0"*64
                got = subprocess.run(wrong_digest, capture_output=True, timeout=45)
                assert got.returncode == 2 and not got.stdout, got
                missing = cmd.copy()
                missing[4] = str(d / "not-installed")
                got = subprocess.run(missing, capture_output=True, timeout=45)
                assert got.returncode == 2 and not got.stdout, got
                paths[2].write_bytes(b"x" * 8_000_001)
                got = subprocess.run(cmd, capture_output=True, timeout=45)
                assert got.returncode == 2 and not got.stdout, got
        # Fault-injected subprocesses are protocol tests, not proof evidence.
        paths[2].write_bytes(raw)
        for name, body in (
            ("extra", "import sys; sys.stdin.buffer.read(); print('valid:PASS\\nextra')"),
            ("multiple", "import sys; sys.stdin.buffer.read(); print('valid:PASS\\nvalid:PASS')"),
            ("stderr", "import sys; sys.stdin.buffer.read(); print('valid:PASS'); print('error',file=sys.stderr)"),
            ("oversized", "import sys; sys.stdin.buffer.read(); sys.stdout.write('x'*1000000)"),
            ("timeout", "import time; time.sleep(10)"),
            ("nonzero", "import sys; sys.stdin.buffer.read(); print('valid:PASS'); sys.exit(3)"),
            ("empty", "import sys; sys.stdin.buffer.read()"),
        ):
            fixture = d / name
            fixture.write_text("#!" + sys.executable + "\n" + body + "\n")
            fixture.chmod(0o700)
            got = subprocess.run([sys.executable, "-I", str(launcher), "--binary", str(fixture),
                                  "--expected-binary-sha256", hashlib.sha256(fixture.read_bytes()).hexdigest(),
                                  "--timeout", "1", *map(str, paths)], capture_output=True, timeout=8)
            assert got.returncode == 2 and not got.stdout, (name, got)
    print("8 interface and acceptance controls and 7 synthetic protocol fault controls passed")

if __name__ == "__main__":
    main()

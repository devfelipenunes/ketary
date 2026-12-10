"""Current-wheel producer, isolated checker CLI acceptance controls."""
import os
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
            cmd = [sys.executable, "-I", str(launcher), "--binary", str(binary), *map(str, paths)]
            got = subprocess.run(cmd, capture_output=True, timeout=45)
            assert (got.returncode, got.stdout) == (code, verdict), got
            if sign == 0:
                got = subprocess.run(cmd + ["--budget", "1"], capture_output=True, timeout=45)
                assert (got.returncode, got.stdout) == (2, b"exhausted\n"), got
                paths[2].write_bytes(raw + b" ")
                got = subprocess.run(cmd, capture_output=True, timeout=45)
                assert (got.returncode, got.stdout) == (2, b"invalid\n"), got
                missing = cmd.copy()
                missing[4] = str(d / "not-installed")
                got = subprocess.run(missing, capture_output=True, timeout=45)
                assert got.returncode == 2 and not got.stdout, got
                paths[2].write_bytes(b"x" * 8_000_001)
                got = subprocess.run(cmd, capture_output=True, timeout=45)
                assert got.returncode == 2 and not got.stdout, got
    print("6 acceptance CLI controls passed")

if __name__ == "__main__":
    main()

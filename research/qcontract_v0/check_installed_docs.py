"""Execute the independent documentation in its own installed environment."""
import importlib.util
from pathlib import Path
import sys
import subprocess
import qcontract as qc

ROOT=Path(__file__).resolve().parents[2]

def main():
    assert sys.flags.isolated
    assert Path(qc.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
    assert importlib.util.find_spec("ketary") is None
    assert importlib.util.find_spec("qiskit") is None
    for name in ("README.md","docs/qcontract/v0-alpha-onboarding.md","docs/qcontract/first-contract.md","docs/qcontract/sdk-definitive-candidate.md"):
        text=(ROOT/name).read_text(encoding="utf-8")
        blocks=text.split("```python\n")[1:]
        assert blocks, name
        ns={}
        for block in blocks:
            exec(compile(block.split("```",1)[0],name,"exec"),ns)
    help_text=subprocess.check_output([sys.executable,"-I","-m","qcontract.preview_cli","--help"],text=True)
    assert help_text.startswith("usage: qcontract "),help_text
    assert "qcontract-preview" not in help_text
    print("All four independent entry documents and canonical CLI help passed without Qiskit or the retired SDK")

if __name__=="__main__":
    main()

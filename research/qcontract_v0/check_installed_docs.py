"""Execute the independent documentation in its own installed environment."""
import importlib.util
from pathlib import Path
import sys
import qcontract_v0_preview as qc

ROOT=Path(__file__).resolve().parents[2]

def main():
    assert sys.flags.isolated
    assert Path(qc.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
    assert importlib.util.find_spec("ketary") is None
    assert importlib.util.find_spec("qiskit") is None
    for name in ("README.md","docs/qcontract/v0-alpha-onboarding.md"):
        text=(ROOT/name).read_text(encoding="utf-8")
        if name=="README.md":
            marker="## Historical SDK"
            assert text.count(marker)==1
            text=text.split(marker,1)[0]
        blocks=text.split("```python\n")[1:]
        assert blocks, name
        ns={}
        for block in blocks:
            exec(compile(block.split("```",1)[0],name,"exec"),ns)
    print("Both independent entry documents passed without the historical SDK or Qiskit")

if __name__=="__main__":
    main()

"""Execute the independent documentation in its own installed environment."""
import importlib.util
import importlib.metadata
import re
from urllib.parse import urlsplit, unquote
from pathlib import Path
import sys
import subprocess
import qcontract as qc

ROOT=Path(__file__).resolve().parents[2]

ACTIVE_DOCS=("README.md","docs/qcontract/current-profile.md",
    "docs/qcontract/alpha-developer-guide.md","docs/qcontract/alpha-performance-first-use.md",
    "docs/qcontract/v0-preview.md","docs/qcontract/v0-alpha-onboarding.md",
    "docs/qcontract/v0-local-release-identity.md","docs/qcontract/alpha-closure-handoff.md")

def audit_active_docs():
    count=0
    for name in ACTIVE_DOCS:
        path=ROOT/name
        text=path.read_text(encoding="utf-8")
        # Local Markdown destinations only; external links and anchor semantics
        # are outside this offline check.
        for raw in re.findall(r"\[[^\]]+\]\(([^)\s]+)\)",text):
            link=urlsplit(raw)
            if link.scheme or link.netloc or not link.path:continue
            target=(path.parent/unquote(link.path)).resolve()
            assert target.is_relative_to(ROOT), (name,raw)
            assert target.exists(), (name,raw)
            count+=1
    assert count>=30,count
    md=importlib.metadata.metadata("qcontract-p02-core-local")
    assert md["Version"] in ("0.1.0a0","0.1.0a0+quality.unified.1")
    assert set(md["Requires-Python"].split(","))=={">=3.12","<3.13"}
    profile=(ROOT/"docs/qcontract/current-profile.md").read_text(encoding="utf-8")
    assert "qcontract_p02_core_local-0.1.0a0-py3-none-any.whl" in profile
    assert "1295b9465324816e3130cc95ec43dbbc24b893eccad6a34cb8fbdfa157f15dcb" in profile
    recommendation=profile.split("\n\n",2)[1]
    assert "qcontract_p02_core_local-0.1.0a0+quality.unified.1-py3-none-any.whl" in recommendation
    assert "0804fe690587a3bbd13c506bc251202a8ce4677ca2f90e6ed7e81df8f6f05a26" in recommendation
    assert "recommended independent local wheel" in recommendation
    assert "recommended frozen core" not in recommendation
    assert "## Rollback and native baseline" in profile
    first_use=(ROOT/"docs/qcontract/alpha-performance-first-use.md").read_text(encoding="utf-8")
    assert "qcontract_p02_core_local-0.1.0a0+quality.unified.1-py3-none-any.whl" in first_use and "0804fe690587a3bbd13c506bc251202a8ce4677ca2f90e6ed7e81df8f6f05a26" in first_use
    assert "qcontract_p02_core_local-0.1.0a0-py3-none-any.whl" not in first_use
    for name in ("README.md","docs/qcontract/v0-alpha-onboarding.md",
                 "docs/qcontract/v0-preview.md","docs/qcontract/alpha-developer-guide.md",
                 "docs/qcontract/alpha-performance-first-use.md"):
        assert "current-profile.md" in (ROOT/name).read_text(encoding="utf-8"),name
    print(f"Active documentation: {count} local link destinations; installed identity matched")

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
    audit_active_docs()
    help_text=subprocess.check_output([sys.executable,"-I","-m","qcontract.preview_cli","--help"],text=True)
    assert help_text.startswith("usage: qcontract "),help_text
    assert "qcontract-preview" not in help_text
    print("All four independent entry documents and canonical CLI help passed without Qiskit or the retired SDK")

if __name__=="__main__":
    main()

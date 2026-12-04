"""Build overlay in scratch directory; never edit the frozen Alpha source."""
from pathlib import Path
import shutil,sys
root=Path(__file__).resolve().parents[2]
target=Path(sys.argv[1]).resolve()
assert not target.exists()
shutil.copytree(root/"packages/qcontract-core",target)
shutil.copy2(Path(__file__).with_name("beta_sdk_candidate.py"),target/"src/qcontract/experimental_beta.py")
p=target/"pyproject.toml"
s=p.read_text(encoding="utf-8")
old='version = "0.1.0a0"'
assert s.count(old)==1
p.write_text(s.replace(old,'version = "0.1.0a0+beta.1"'),encoding="utf-8")

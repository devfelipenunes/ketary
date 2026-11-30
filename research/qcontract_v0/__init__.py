"""Source-checkout compatibility namespace for historical research tests.

The product modules live in packages/qcontract-core. Existing research
imports retain their namespace while loading the authoritative source.
No runtime dependency on this shim is included in the installed wheel.
"""
from pathlib import Path

_CORE = Path(__file__).resolve().parents[2] / "packages/qcontract-core/src/qcontract_v0_preview"
if not _CORE.is_dir():
    raise ImportError("canonical QContract core source is missing")
__path__.append(str(_CORE))

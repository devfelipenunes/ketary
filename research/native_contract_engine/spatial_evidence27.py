"""Historical import entrypoint; authoritative source is under packages/."""
from pathlib import Path as _QContractSourcePath
_qcontract_source = _QContractSourcePath(__file__).resolve().parents[2] / "packages/qcontract-native-api/runtime_sources/spatial_evidence27.py"
exec(compile(_qcontract_source.read_bytes(), str(_qcontract_source), "exec"), globals())
del _qcontract_source, _QContractSourcePath

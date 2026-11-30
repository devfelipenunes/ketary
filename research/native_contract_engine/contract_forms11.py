"""Historical import entrypoint; authoritative source is under packages/."""
from pathlib import Path as _QContractSourcePath
_qcontract_source = _QContractSourcePath(__file__).resolve().parents[2] / "packages/qcontract-native-api/runtime_sources/contract_forms11.py"
exec(compile(_qcontract_source.read_bytes(), str(_qcontract_source), "exec"), globals())
del _qcontract_source, _QContractSourcePath

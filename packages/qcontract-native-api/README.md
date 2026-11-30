# Native Alpha Python facade — source owner

The public Python facade, type stub and build metadata are owned here. The legacy mathematical modules remain in `research/native_contract_engine` and are selected by the existing explicit staging allowlist. Build through `research/native_contract_engine/stage_alpha.py`; this directory is not a direct wheel build project yet. The temporary import `qcontract` and distribution name remain unchanged. No mathematical behavior or dependency changes.

The 32 allowlisted mathematical source modules are owned by `runtime_sources/`. The historical research entrypoints execute these same source files in their original module namespace for regression compatibility; they do not contain separate implementations. The wheel staging script reads only the owned sources, still selecting the existing audited declaration allowlist. This is not a direct-build native facade package yet; historical-only declarations are excluded from the wheel.

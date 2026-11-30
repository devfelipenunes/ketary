# QContract standalone core — canonical source migration candidate

Build directly from this directory with Python 3.12: `python -m pip wheel --no-deps --wheel-dir dist .`. The temporary distribution and import names remain unchanged to avoid a collision with the existing native Alpha `qcontract` namespace. The research corpus is retained during migration, and CI rejects source drift. This is not an authorized public release or the native ten-family distribution.

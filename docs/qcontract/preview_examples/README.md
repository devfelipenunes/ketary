# Three verified Python projects

Use a clean Python 3.12 virtual environment and the exact local preview
wheel from the qualification workflow. See [the preview guide](../v0-preview.md).
Install pytest 8.3.5 into that environment and run:

```sh
python -I -m pytest --import-mode=importlib -q docs/qcontract/preview_examples/test_verified_projects.py
```

The examples demonstrate Bell-state phase debugging with a replayable FAIL,
1024-wire structured GHZ verification and cancellation of redundant gates,
and compute-copy-uncompute with a workspace qubit. The last example checks
all-input Pauli transitions separately from a prepared zero-input execution.
It does not prove arbitrary module substitution or arbitrary ancilla semantics.
These are author-created integration controls, not independent user studies.
The CLI and checked execution are still limited to the ideal Clifford profile.

CI also checks the preview wheel's RECORD hashes, own license metadata,
module allowlist and source bytes. These are integrity checks, not a
third-party supply-chain security assessment or production certification.

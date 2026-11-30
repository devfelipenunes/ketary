# QContract standalone core — local experimental distribution

Canonical source owner for the independent Python core. Build directly with
Python 3.12: `python -m pip wheel --no-deps --wheel-dir dist .`. Legacy
qualification scripts stage byte-identical source and metadata from here.
Historical tests import this source via a source-checkout-only compatibility
namespace; the installed wheel never includes the research directory.

The temporary distribution and import names remain unchanged to avoid a
collision with the native Alpha `qcontract` namespace. No authorized public
release or claim of general quantum correctness.

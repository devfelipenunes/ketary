# Local distribution and recovery rehearsal

This is a local-profile check for #855. The public names and R14 D0–D8 are not authorized. The Alpha runtime tree is unchanged relative to the reviewed source 006e87629329bcc8b3608a7445e5ffb230ca1e9e; the current checkout's rebuilt artifact need not be byte-identical to the historical audited wheel.

On Linux, Windows and macOS, build the local Alpha and separately staged Beta.2 wheels, validate every RECORD entry and Python/optional dependency metadata, reject a deliberately corrupted fixture, install into separate fresh environments without an index, run CLI help and portable positive/negative Bell checks, uninstall the experimental profile, and reconstruct Alpha in a fresh environment. A Beta GHZ smoke verifies the explicit experimental interface.

Reproduce using Python 3.12 and preinstalled pinned setuptools 80.9.0, wheel 0.45.1 and packaging 25.0:

```sh
python scripts/release/rehearse_local_profile_recovery.py
```

The script does not publish, reserve names, or reconfigure credentials. The supported range is checked in metadata; an actual unsupported-interpreter installation, native wheel profile, combined interop, legal and publisher clearance, and participant testing remain separate. Build environment dependency acquisition in CI is online; wheel installation is offline. CI results are required before any qualification claim.

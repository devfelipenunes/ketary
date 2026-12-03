# A05/A07/A08 integration evidence and decision

A01: #816 consolidates exact #814 head
66b22bc9cd41f692e3b4f7aa8605d0d7267e736a (contains #808/#809/#814).
Matrix 47196746823 approved; core wheel SHA256
2bb45b1b45836a9469cbfe4855ee14c0a2c9451335041fd8fd122f7f2b786c51.
Keep predecessor PRs open until review; avoid merging overlapping changes.
A02/A03/A04: #817 explicit experimental interfaces only, separate CI.
A05: keep Lean as external verification profile, not default runtime.
A06: exact integrated CI and negative controls required, including installed
modules and old default API parity.
A07: dedicated-host timing is outstanding. Run the paired harness below,
especially 8/100/10 and 1024/4096/64. Record host, load, affinity and raw
samples. No timing assertion on shared CI.
A08: freeze exact integrated head after approved tests; no tag, publish
or main merge without owner authorization. Keep #807 and #810–#815 research
evidence, not dependencies of the initial core candidate.

## Reproduce A05

Use the trusted owner-controlled artifact from run 47180615579,
artifact 15762399125. Archive SHA256
34f75b7a37ab3894e9b8f5cf890798e01e34505860f1976148ed767cc7f969f5;
source commit 230b892b4ea757086b27a3769e4bcd1a39d1a466; stripped Linux x86-64
binary SHA256 bc76babf1e9faa005fff0914b505747a53c217ccff9f7ec39888b13cb7e03a73.
Install exact #816 core wheel in a Python 3.12 venv, check digest, extract
trusted binary and set executable permission. Run:
```sh
python -I research/qcontract_v0/qualify_alpha_lean_interop.py /trusted/qcontract-verify-stripped lean-interop.json
```
Local diagnostic on Python 3.13.5: 56 controls, 12 cases, three paired
one-shot samples each. Report SHA256
8ba6df4236cfb3a37d9b445ee782b248b125a27274b156cff470f056596573cc.
PASS width8/depth100 Python 0.592013ms vs adaptive 33.297063ms; width64/1000
7.585501 vs 33.390819ms; width1024/4096 45.895904 vs 256.870266ms.
Startup and framing included; no persistent-session comparison.
Do not bundle Linux executable in pure core wheel. This tests interoperability
not entire JSON codec proof or cross-platform native distribution.

## Reproduce A07

Create isolated Python 3.12 environments from pinned baseline and candidate
wheels, record hashes, run on the same controlled host:
```sh
python research/qcontract_v0/replicate_alpha_lifecycle.py /path/frozen/bin/python /path/candidate/bin/python paired-lifecycle.json
```
On Windows supply each Scripts/python.exe. This checks identical evidence and
outcomes, alternates child order, separates warm lifecycle timing from launch.
No hardware is reserved by this script. Do not treat CI as dedicated host.

#!/usr/bin/env bash
# Local source-build candidate. No downloading, package publication or SDK import.
set -euo pipefail
staged=0
if [[ "$#" == 2 && "$1" == --staged ]]; then staged=1; shift; fi
if [[ $# != 1 ]]; then echo "Usage: bash $0 NEW_BUILD_DIRECTORY" >&2; exit 2; fi
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
src="$root/research/qcontract_lean"
[[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]
# Refuse to overwrite any existing directory, including partial builds.
if [[ "$staged" == 0 ]]; then mkdir -- "$1"; fi
build="$(cd -- "$1" && pwd -P)"
python3 - "$src" "$build" "$staged" <<'PY'
import hashlib,json,pathlib,shutil,sys
src,dest=map(pathlib.Path,sys.argv[1:3])
staged=sys.argv[3]=="1"
m=json.loads((src/"maintained-source.json").read_text())
assert m["schema"]=="qcontract.lean-maintained-source/v1" and len(m["files"])==27
assert m["origin_commit"]=="230b892b4ea757086b27a3769e4bcd1a39d1a466"
for name,expected in m["files"].items():
    rel=pathlib.Path(name)
    assert not rel.is_absolute() and ".." not in rel.parts
    p=src/rel
    raw=p.read_bytes()
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==expected,name
    target=dest/rel
    if staged:
        assert target.read_bytes()==raw,name
    else:
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(p,target)
PY
cd "$build"
export LEAN_PATH=.
mkdir native-build
lean --version | tee native-build/toolchain.txt
grep -F 'version 4.32.2, x86_64-unknown-linux-gnu, commit f3b06c705e6c85f5314019d5d3baab0fec5b580c, Release' native-build/toolchain.txt
for mod in LocalPauli CertificateSoundness CircuitSemantics WidePauli WideCertificate MaskBoundary TraceBoundary JsonTrace PackedRefinement PackedCertificate VerdictBoundary VerifyCli; do
  lean -o "$mod.olean" "$mod.lean" 2>&1 | tee "native-build/$mod.audit"
  lean -c "native-build/$mod.c" "$mod.lean"
  leanc -O2 -c "native-build/$mod.c" -o "native-build/$mod.o"
done
leanc -O2 -Wl,-Map,native-build/checker-link.map -o native-build/qcontract-verify native-build/*.o
strip --strip-all native-build/qcontract-verify
echo "bc76babf1e9faa005fff0914b505747a53c217ccff9f7ec39888b13cb7e03a73  native-build/qcontract-verify" | sha256sum -c -
sha256sum native-build/qcontract-verify > native-build/binary.sha256
echo "Local candidate built; no independent review or public distribution approval."

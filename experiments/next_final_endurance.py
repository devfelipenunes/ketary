"""Qualification-only: sequential endurance, isolation and independent dense oracle."""
import argparse
import gc
import json
import os
import platform
import resource
import sys
import time
import tracemalloc
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from qcontract_v0_preview import Circuit, Observable, ContractIR, state_eigen, transition
from qcontract_v0_preview.domains import NamedDomain, CleanInput
from qcontract_v0_preview.next_session import VerificationSession
from qcontract_v0_preview.portable_clifford import produce
from qcontract_v0_preview.portable_report import check_report


def rss_kib():
    # Linux current resident memory, not lifetime high-water mark.
    return int(Path("/proc/self/statm").read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE") // 1024


def dense_oracle():
    # Independent two-qubit amplitude evolution, no QContract image/replay oracle.
    import math
    n = 2
    def apply(v, gate, a, b=None):
        out = [0j] * len(v)
        for j, amp in enumerate(v):
            bit = (j >> a) & 1
            if gate == "h":
                out[j & ~(1 << a)] += amp / math.sqrt(2)
                out[j | (1 << a)] += amp * (-1 if bit else 1) / math.sqrt(2)
            elif gate in ("s", "sdg"):
                out[j] += amp * ((1j if gate == "s" else -1j) if bit else 1)
            elif gate == "z":
                out[j] += amp * (-1 if bit else 1)
            elif gate == "x":
                out[j ^ (1 << a)] += amp
            elif gate == "cx":
                out[j ^ ((1 << b) if bit else 0)] += amp
            else:
                raise AssertionError(gate)
        return out
    def evolve(v, ops):
        for op in ops:
            v = apply(v, *op)
        return v
    def pauli(v, x, z, sign):
        out = [0j] * len(v)
        for j, amp in enumerate(v):
            out[j ^ x] = amp * (1j ** ((x & z).bit_count())) * (-1 if (sign + (j & z).bit_count()) % 2 else 1)
        return out
    cases = [(), (("h",0),), (("s",0),), (("sdg",1),), (("x",1),),
             (("z",0),), (("cx",0,1),), (("cx",1,0),),
             (("h",0),("s",1),("cx",0,1),("sdg",0),("h",1)),
             (("cx",1,0),("h",0),("s",0),("cx",0,1),("z",1))]
    basis = [[complex(i == j) for i in range(4)] for j in range(4)]
    paulis = [(x,z,s) for x in range(4) for z in range(4) for s in range(2)]
    session = VerificationSession()
    checks = 0
    for ops in cases:
        circ = Circuit(n)
        for op in ops:
            circ.append(*op)
        p = circ.snapshot()
        evolved = [evolve(v, ops) for v in basis]
        for after in paulis:
            target = [pauli(v, *after) for v in evolved]
            matches = [before for before in paulis if all(
                abs(a-b) < 1e-10 for v,t in zip(basis,target)
                for a,b in zip(evolve(pauli(v,*before),ops),t))]
            assert len(matches) == 1, (ops, after, matches)
            x,z,s = matches[0]
            a = Observable(n,*after)
            plan = ContractIR(n, (transition("exact",before=Observable(n,x,z,s),after=a),
                                  transition("flipped",before=Observable(n,x,z,s^1),after=a)))
            result = session.evaluate(p,plan,evidence=True)
            assert tuple(row.verdict for row in result.rows) == ("PASS","FAIL")
            assert result.portable_evidence_complete
            checked = check_report(p,plan,result.wide_evidence)
            assert tuple(row.verdict for row in checked.rows) == ("PASS","FAIL")
            checks += 2
    return checks


def endurance(iterations, native):
    counts = Counter()
    z = Observable.from_label("Z")
    plan = ContractIR(1,(state_eigen("zero",observable=z),))
    fixtures = []
    for i in range(16):
        c = Circuit(1)
        for _ in range(i % 8 + 1):
            c.z(0)
        p = c.snapshot()
        claim = transition(str(i),before=z,after=z)
        fixtures.append((p,claim,produce(p,claim)))
    large = Circuit(1024)
    for i in range(1,1024):
        large.cx(0,i)
    large = large.snapshot()
    wide = ContractIR(1024,(state_eigen("zero",observable=Observable(1024,0,1)),))
    native_p = Circuit(2).snapshot()
    native_plan = ContractIR(2,(NamedDomain("clean",CleanInput((0,))),))
    bad = Circuit(1).x(0).snapshot()
    sessions = [VerificationSession(allow_native=native,cache_entries=8,cache_bytes=65536) for _ in range(2)]
    def control(i):
        s = sessions[i % 2]
        p,c,raw = fixtures[(i//2) % len(fixtures)]
        assert s.evaluate(p,plan).accepted
        counts["evaluations"] += 1
        if i % 10 == 0:
            leaf = ((p,c,raw),)
            assert s.compose(leaf).status == "valid"
            assert s.compose(leaf).hits == 1
            assert s.compose(((p,c,b"{}"),)).status == "invalid"
            counts["cache_controls"] += 3
        if i % 127 == 0:
            assert not s.evaluate(bad,plan,evidence=True).accepted
            r = s.evaluate(p,plan,evidence=True)
            assert r.accepted and r.portable_evidence_complete
            assert check_report(p,plan,r.wide_evidence).status == "valid"
            counts["evidence_controls"] += 2
        if i % 251 == 0:
            assert s.evaluate(large,wide).accepted
            assert s.evaluate(p,plan).accepted
            counts["large_switches"] += 1
        if i % 499 == 0:
            r = s.evaluate(native_p,native_plan)
            assert r.accepted == native and r.rows[0].verdict == ("PASS" if native else None)
            counts["native_route_controls"] += 1
        if i % 997 == 0:
            with patch("qcontract_v0_preview.next_session._report_from_verdicts",return_value=b"{}"):
                try:
                    s.evaluate(p,plan,evidence=True)
                except RuntimeError:
                    pass
                else:
                    raise AssertionError("producer failure accepted")
            assert s.evaluate(p,plan,evidence=True).portable_evidence_complete
            fresh = VerificationSession(cache_entries=8,cache_bytes=65536)
            assert fresh.compose(((p,c,raw),)).hits == 0
            assert s.compose(((p,c,raw),)).status == "valid"
            s.clear()
            assert s.compose(((p,c,raw),)).hits == 0
            counts["recovery_and_isolation"] += 1
    # Warmup before comparing retained allocations. Measure at identical intervals.
    tracemalloc.start(1)
    for i in range(2000):
        control(i)
    counts.clear()
    samples = []
    def sample(i):
        gc.collect()
        current,peak = tracemalloc.get_traced_memory()
        samples.append(dict(iteration=i,python_retained_bytes=current,python_peak_bytes=peak,
                            current_rss_kib=rss_kib(),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    sample(0)
    start = time.perf_counter()
    for i in range(iterations):
        control(i)
        if (i+1) % 10000 == 0 or i+1 == iterations:
            sample(i+1)
    for s in sessions:
        s.clear()
    sample(iterations)
    elapsed = time.perf_counter()-start
    tracemalloc.stop()
    retained_growth = max(0,samples[-1]["python_retained_bytes"]-samples[0]["python_retained_bytes"])
    rss_growth = max(0,samples[-1]["current_rss_kib"]-samples[0]["current_rss_kib"])
    return dict(native=native,iterations=iterations,counts=dict(counts),samples=samples,
                elapsed_seconds=elapsed,python_retained_growth_bytes=retained_growth,
                current_rss_growth_kib=rss_growth,
                preliminary_python_gate=retained_growth <= 2*1024*1024,
                preliminary_rss_gate=rss_growth <= 64*1024,
                scope="Linux shared runner; screening thresholds, not a proof of absence of leaks or controlled performance")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--native",action="store_true")
    parser.add_argument("--iterations",type=int,default=100000)
    args = parser.parse_args()
    if not 1 <= args.iterations <= 100000:
        parser.error("iterations out of range")
    result = endurance(args.iterations,args.native)
    result.update(dense_oracle_controls=dense_oracle(),python=sys.version,platform=platform.platform(),
                  commit=os.environ.get("QCONTRACT_QUALIFICATION_SHA","local-unpinned"))
    print(json.dumps(result,indent=2),flush=True)
    assert result["preliminary_python_gate"] and result["preliminary_rss_gate"], "retained memory screening threshold exceeded"

if __name__ == "__main__":
    main()

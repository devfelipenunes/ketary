"""Linux sampled resident-memory pilot for matched verification workload.

Parent samples child VmRSS during work, excluding import/setup. Sampled
peaks are lower bounds; not allocation totals or a dedicated-host claim.
"""
import json
import os
import pathlib
import subprocess
import sys
import time

WIDTHS = (4, 8, 12)
REPS = 10


def worker(route, width):
    import numpy as np
    if route == "control":
        def work():
            b = bytearray(32*1024*1024)
            for i in range(0, len(b), 4096):
                b[i] = 1
            time.sleep(0.08)
            return len(b)
        expected = 32*1024*1024
    else:
        from qiskit import QuantumCircuit
        from qiskit.quantum_info import Statevector, Pauli
        c = QuantumCircuit(width)
        c.h(0)
        for i in range(1,width):
            c.cx(0,i)
        c.t(0)
        expected = ("FAIL", "PASS")
        labels = ("X"*width, "Z"+"I"*(width-2)+"Z")
        if route == "qcontract":
            from _qcontract_native_api import Plan, prepare, zero_input
            plan = Plan(tuple(zero_input(label, stabilizes=label) for label in labels))
            def work():
                p = prepare(c)
                return tuple(r.status for _,r in plan.verify(p).results)
        elif route == "numeric":
            observables = tuple(Pauli(label) for label in labels)
            def work():
                v = Statevector.from_instruction(c)
                return tuple("PASS" if np.isclose(v.expectation_value(o),1,rtol=0,atol=1e-12) else "FAIL" for o in observables)
        else:
            raise ValueError(route)
    print("READY", flush=True)
    if sys.stdin.readline().strip() != "GO":
        raise RuntimeError("handshake")
    times = []
    for _ in range(1 if route == "control" else REPS):
        start = time.perf_counter_ns()
        result = work()
        times.append(time.perf_counter_ns()-start)
        assert result == expected, (route,width,result,expected)
    print(json.dumps({"result":result,"times_ns":times}),flush=True)


def rss(pid):
    try:
        for line in pathlib.Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1])
    except (FileNotFoundError, ProcessLookupError):
        pass
    return None


def measure(route,width):
    p = subprocess.Popen([sys.executable,"-I",__file__,"worker",route,str(width)],
                         stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    try:
        if p.stdout.readline().strip() != "READY":
            raise RuntimeError("worker initialization failed")
        baseline = rss(p.pid)
        assert baseline is not None
        p.stdin.write("GO\n")
        p.stdin.flush()
        samples = []
        deadline = time.monotonic()+90
        while p.poll() is None:
            if time.monotonic() > deadline:
                raise TimeoutError(route)
            value = rss(p.pid)
            if value is not None:
                samples.append(value)
            time.sleep(0.001)
        result = json.loads(p.stdout.readline())
        assert p.returncode == 0 and samples
        peak = max([baseline]+samples)
        return {"route":route,"width":width,"baseline_rss_kib":baseline,
                "sampled_peak_rss_kib":peak,"sampled_delta_kib":peak-baseline,
                "sample_count":len(samples),"raw_rss_kib":samples,**result}
    finally:
        if p.poll() is None:
            p.kill()
        p.wait()


def main():
    assert sys.platform.startswith("linux")
    control = measure("control",0)
    assert control["sampled_delta_kib"] >= 16*1024, control
    rows = [measure(route,n) for n in WIDTHS for route in ("qcontract","numeric") for _ in range(3)]
    print(json.dumps({"scope":"shared Linux sampled RSS, matched ideal phase-GHZ predicate; exact vs numeric tolerance",
                      "interval_target_ms":1,"positive_control":control,"rows":rows,
                      "limitations":"lower-bound peak; short spikes may be missed; zero delta is unresolved, not zero allocation; timing includes prepare+verify or state simulation+expectations"},
                     indent=2,allow_nan=False))


if __name__ == "__main__":
    if len(sys.argv)>1:
        assert sys.argv[1]=="worker"
        worker(sys.argv[2],int(sys.argv[3]))
    else:
        main()

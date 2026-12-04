"""Opt-in experimental replay pool for trusted local Python applications.

Single owner thread; bounded batches and pending futures. No implicit
workers, automatic fallback, active-process kill or execution authorization.
Use a main guard with spawn, including on Windows. Cancellation stops
admission, cancels queued futures and drains running bounded tasks.
"""
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from dataclasses import dataclass
import multiprocessing as mp
import threading
import os
import time
from .models import ProgramIR
from .contracts import Claim
from .portable_clifford import MAX_BYTES, Replay, replay, validate_inputs
from .experimental_binary import replay_binary

@dataclass(frozen=True, slots=True)
class ReplayRequest:
    program: ProgramIR
    claim: Claim
    evidence: bytes
    encoding: str = "json"
    max_work: int = 2_000_000

    def __post_init__(self):
        validate_inputs(self.program, self.claim, self.max_work)
        if type(self.evidence) is not bytes or len(self.evidence) > MAX_BYTES:
            raise ValueError("bounded evidence bytes")
        if type(self.encoding) is not str or self.encoding not in ("json", "binary"):
            raise ValueError("explicit encoding")

@dataclass(frozen=True, slots=True)
class BatchReplay:
    route: str
    results: tuple[Replay, ...]
    peak_pending: int

class ReplayCancelled(RuntimeError):
    """Batch stopped; no partial result is returned."""

def _replay_one(req):
    fn = replay if req.encoding == "json" else replay_binary
    return fn(req.program, req.claim, req.evidence, max_work=req.max_work)

def _admit(requests):
    if type(requests) is not tuple or not 1 <= len(requests) <= 1000:
        raise ValueError("bounded request tuple")
    if any(type(r) is not ReplayRequest for r in requests):
        raise TypeError("typed replay requests")
    work = sum(max(1, len(r.program.operations)) for r in requests)
    if work > 2_000_000 or sum(len(r.evidence) for r in requests) > 32_000_000:
        raise ValueError("aggregate cap")
    return work

def _worker_ready():
    # Trusted warm-up task only; no certificate or execution authorization.
    time.sleep(0.05)
    return os.getpid()

def _route(mode, workers, requests, work, prepared=False):
    if mode == "serial":
        return "serial"
    if mode == "process":
        return "process"
    # Conservative starting policy from the matched 32-request pilot.
    # Diagnostic until held-out measurements; never used unless opted in.
    plausible = tuple(r for r in requests if len(r.evidence) >= 128 and
                      r.max_work >= len(r.program.operations))
    if (prepared and workers >= 2 and len(plausible) >= 32 and
            sum(max(1, len(r.program.operations)) for r in plausible) >= 32_000):
        return "process"
    return "serial"

class ReplayPool:
    def __init__(self, *, mode="serial", max_workers=1):
        if type(mode) is not str or mode not in ("serial", "process", "auto"):
            raise ValueError("mode")
        if type(max_workers) is not int or not 1 <= max_workers <= 8:
            raise ValueError("worker cap")
        self._mode = mode
        self._workers = max_workers
        self._owner = None
        self._closed = False
        self._pool = None
        self._prepared = False

    def __enter__(self):
        if self._closed or self._owner is not None:
            raise RuntimeError("single-use pool context")
        self._owner = threading.get_ident()
        return self

    def _check(self):
        if self._closed or self._owner != threading.get_ident():
            raise RuntimeError("active owner context required")

    def _ensure_pool(self):
        if self._pool is None:
            self._pool = ProcessPoolExecutor(max_workers=self._workers, mp_context=mp.get_context("spawn"))

    def prepare(self):
        """Explicitly pay spawn cost before auto dispatch; return observed worker count.

        Not a guarantee that every worker is already warm. Serial mode has no pool.
        """
        self._check()
        if self._mode == "serial":
            raise ValueError("serial mode has no process pool")
        try:
            self._ensure_pool()
            futures = [self._pool.submit(_worker_ready) for _ in range(2 * self._workers)]
            count = len({f.result() for f in futures})
            self._prepared = count >= 2
            return count
        except BaseException:
            self.close()
            raise

    def close(self):
        if self._closed:
            return
        self._check()
        self._closed = True
        if self._pool is not None:
            pool, self._pool = self._pool, None
            pool.shutdown(wait=True, cancel_futures=True)

    def __exit__(self, *args):
        self.close()

    def verify_many(self, requests, *, cancel=None):
        self._check()
        work = _admit(requests)
        if cancel is not None and not isinstance(cancel, threading.Event):
            raise TypeError("threading.Event required")
        def check_cancel():
            if cancel is not None and cancel.is_set():
                raise ReplayCancelled("batch cancelled")
        check_cancel()
        route = _route(self._mode, self._workers, requests, work, self._prepared)
        if route == "serial":
            results = []
            for req in requests:
                check_cancel()
                results.append(_replay_one(req))
            check_cancel()
            return BatchReplay(route, tuple(results), 0)
        pending = {}
        results = [None] * len(requests)
        next_index = peak = 0
        limit = 2 * self._workers
        try:
            self._ensure_pool()
            while next_index < len(requests) or pending:
                check_cancel()
                while next_index < len(requests) and len(pending) < limit:
                    check_cancel()
                    f = self._pool.submit(_replay_one, requests[next_index])
                    pending[f] = next_index
                    next_index += 1
                    peak = max(peak, len(pending))
                if not pending:
                    break
                done, _ = wait(tuple(pending), timeout=0.05, return_when=FIRST_COMPLETED)
                for f in done:
                    results[pending.pop(f)] = f.result()
            check_cancel()
            return BatchReplay(route, tuple(results), peak)
        except BaseException:
            for f in pending:
                f.cancel()
            # Poison the executor on failure/cancellation; drain active work.
            # The caller must create a new context to retry.
            self.close()
            raise
